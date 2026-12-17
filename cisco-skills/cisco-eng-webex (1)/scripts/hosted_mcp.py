#!/usr/bin/env python3
"""Bounded Streamable HTTP MCP client; private configuration and explicit writes."""
import os as _os
import shutil as _shutil
import subprocess as _subprocess
import sys as _sys

if _sys.version_info < (3, 9):
    # RHEL8 ADS hosts default to Python 3.6: re-run with the newest Python 3.9+ on this host.
    for _name in ('python3.14', 'python3.13', 'python3.12', 'python3.11', 'python3.10', 'python3.9'):
        _exe = _shutil.which(_name)
        if _exe and _subprocess.call([_exe, '-c', 'import sys; sys.exit(sys.version_info < (3, 9))'],
                                     stdout=_subprocess.DEVNULL, stderr=_subprocess.DEVNULL) == 0:
            _os.execv(_exe, [_exe, _os.path.abspath(__file__)] + _sys.argv[1:])
    _sys.exit('%s needs Python 3.9 or later (this is %d.%d); install or select a newer python3'
              % (_os.path.basename(__file__), _sys.version_info[0], _sys.version_info[1]))
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import urllib.error
import urllib.parse
import urllib.request

LIMIT = 8 * 1024 * 1024
READS = frozenset('''get_my_details list_rooms get_room get_direct_messages
list_messages get_message list_people get_person list_memberships list_meetings
get_meeting list_meeting_participants get_meeting_participant list_meeting_invitees
list_meeting_registrants get_meeting_registrant list_recordings get_recording
list_transcripts get_transcript download_transcript get_meeting_summary
list_closed_captions list_call_history get_call_details list_voicemails
get_voicemail list_locations get_location list_floors get_floor
get_meeting_preferences get_personal_meeting_room get_audio_preferences
get_video_preferences get_scheduling_options get_meeting_sites list_webhooks
get_webhook get_webhook_resources list_workspaces get_workspace'''.split())


class Error(Exception):
    pass


def private_json(path):
    fd = os.open(Path(path).expanduser(), os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    with os.fdopen(fd, 'r') as stream:
        st = os.fstat(stream.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise Error('Private input must be an owned regular file with mode 0600')
        text = stream.read(LIMIT + 1)
        if len(text.encode()) > LIMIT:
            raise Error('Private input exceeds limit')
        return json.loads(text)


def private_save(path, data):
    path = Path(path).expanduser()
    skill = Path(__file__).resolve().parents[1]
    if path.resolve() == skill or skill in path.resolve().parents:
        raise Error('Runtime output must stay outside the skill')
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    with os.fdopen(fd, 'w') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n')


def endpoint(config):
    url = config.get('url', '')
    u = urllib.parse.urlsplit(url)
    if (u.scheme not in {'http', 'https'} or not u.hostname or u.username or u.password
            or u.query or u.fragment or any(ord(c) < 32 for c in url)):
        raise Error('Use one explicitly configured HTTP(S) MCP endpoint without credentials/query')
    if u.scheme == 'http' and u.hostname not in {'127.0.0.1', 'localhost', '::1'} and config.get('allow_insecure_http') is not True:
        raise Error('Non-loopback HTTP requires explicit allow_insecure_http for the authorized deployment')
    return url


def credential(config):
    if bool(config.get('token_env')) == bool(config.get('token_file')):
        raise Error('Configure exactly one token_env or token_file')
    if config.get('token_env'):
        token = os.environ.get(config['token_env'], '')
    else:
        path = Path(config['token_file']).expanduser()
        fd = os.open(path, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
        with os.fdopen(fd, 'r') as stream:
            st = os.fstat(stream.fileno())
            if not stat.S_ISREG(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
                raise Error('Token file must be owned, regular and mode 0600')
            token = stream.read(16385).strip()
    if not token or len(token) > 16384 or any(ord(c) < 33 or ord(c) > 126 for c in token):
        raise Error('Missing or invalid private MCP bearer credential')
    return token


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, url, token, timeout=45):
        self.url, self.token, self.timeout = url, token, timeout
        self.session, self.protocol, self.counter = None, None, 0
        # Default HTTPS certificate/hostname validation remains enabled.
        self.opener = urllib.request.build_opener(NoRedirect())

    def rpc(self, method, params=None, notification=False):
        self.counter += 1
        message = {'jsonrpc': '2.0', 'method': method}
        if params is not None:
            message['params'] = params
        if not notification:
            message['id'] = self.counter
        body = json.dumps(message).encode()
        if len(body) > LIMIT:
            raise Error('Request exceeds limit')
        headers = {'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json',
                   'Accept': 'application/json, text/event-stream'}
        if self.session:
            headers['Mcp-Session-Id'] = self.session
        if self.protocol:
            headers['MCP-Protocol-Version'] = self.protocol
        request = urllib.request.Request(self.url, data=body, headers=headers, method='POST')
        try:
            response = self.opener.open(request, timeout=self.timeout)
        except urllib.error.HTTPError as exc:
            raise Error('MCP HTTP status ' + str(exc.code) + '; no automatic retry') from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise Error('MCP transport failed; reconcile any dispatched write before retrying') from None
        with response:
            sid = response.headers.get('Mcp-Session-Id')
            if sid:
                if len(sid) > 1024 or any(ord(c) < 33 or ord(c) > 126 for c in sid):
                    raise Error('Invalid MCP session header')
                self.session = sid
            if notification:
                return None
            if response.headers.get_content_type() == 'text/event-stream':
                used, chunks, result = 0, [], None
                while True:
                    line = response.readline(LIMIT + 1)
                    used += len(line)
                    if used > LIMIT:
                        raise Error('MCP response exceeds limit')
                    if not line:
                        break
                    line = line.decode('utf-8').rstrip('\r\n')
                    if line.startswith('data:'):
                        chunks.append(line[5:].lstrip())
                    elif not line and chunks:
                        item = json.loads('\n'.join(chunks)); chunks = []
                        if item.get('id') == message['id']:
                            result = item
                            break
                if result is None:
                    raise Error('No matching MCP response; reconcile any dispatched write')
            else:
                raw = response.read(LIMIT + 1)
                if len(raw) > LIMIT:
                    raise Error('MCP response exceeds limit')
                result = json.loads(raw)
        if result.get('id') != message['id'] or 'error' in result or 'result' not in result:
            raise Error('Invalid or error MCP response; raw error omitted')
        return result['result']

    def initialize(self):
        result = self.rpc('initialize', {'protocolVersion': '2024-11-05', 'capabilities': {},
                          'clientInfo': {'name': 'webex-skill-client', 'version': '1.0'}})
        self.protocol = result['protocolVersion']
        if not isinstance(self.protocol, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', self.protocol):
            raise Error('Invalid negotiated MCP protocol version')
        self.rpc('notifications/initialized', notification=True)

    def tools(self):
        tools, cursor, seen = [], None, set()
        for _ in range(20):
            page = self.rpc('tools/list', {'cursor': cursor} if cursor else {})
            tools.extend(page.get('tools', []))
            cursor = page.get('nextCursor')
            if not cursor:
                return tools
            if cursor in seen:
                raise Error('Tool pagination stalled')
            seen.add(cursor)
        raise Error('Tool pagination limit reached')

    def call(self, name, args):
        return self.rpc('tools/call', {'name': name, 'arguments': args})


def payload(result):
    for item in result.get('content', []):
        if item.get('type') == 'text':
            try:
                return json.loads(item['text'])
            except ValueError:
                pass
    return result.get('structuredContent', {})


def identity(client, expected, required=False):
    if required and not expected:
        raise Error('Configure expected_email before a hosted write')
    result = client.call('get_my_details', {})
    me = payload(result)
    if result.get('isError') or not isinstance(me, dict) or not me.get('id'):
        raise Error('Current-user identity could not be verified')
    if expected and expected.casefold() not in [x.casefold() for x in me.get('emails', [])]:
        raise Error('Hosted account differs from the configured current user')
    return {'authenticated': True, 'expected_identity_verified': bool(expected)}


def digest(url, tool, arguments, expected_email=None):
    data = {'url': url, 'tool': tool, 'arguments': arguments,
            'expected_email': expected_email.casefold() if expected_email else None}
    return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', default=os.environ.get('WEBEX_MCP_CONFIG', str(Path.home()/'.config/codex-services/webex-mcp.json')))
    parser.add_argument('--output')
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('doctor')
    p = sub.add_parser('tools'); p.add_argument('--tool')
    p = sub.add_parser('call'); p.add_argument('--tool', required=True); p.add_argument('--arguments-file', required=True)
    p.add_argument('--summary', action='store_true'); p.add_argument('--plan', action='store_true')
    p.add_argument('--execute', action='store_true'); p.add_argument('--approved-sha256')
    p.add_argument('--operation-key', default='once')
    args = parser.parse_args(argv)
    config = private_json(args.config)
    if not isinstance(config, dict) or not isinstance(config.get('url'), str):
        raise Error('Private configuration must contain a string url')
    if config.get('expected_email') is not None and not isinstance(config['expected_email'], str):
        raise Error('expected_email must be a string')
    url = endpoint(config)
    arguments = private_json(args.arguments_file) if args.command == 'call' else {}
    if not isinstance(arguments, dict):
        raise Error('Tool arguments must be a JSON object')
    write = args.command == 'call' and args.tool not in READS
    sha = digest(url, args.tool, arguments, config.get('expected_email')) if args.command == 'call' else None
    if args.command == 'call' and args.plan:
        return {'ok': True, 'sent': False, 'tool': args.tool, 'write': write, 'approved_sha256': sha}
    if write and (not args.execute or args.approved_sha256 != sha):
        raise Error('Write requires final human confirmation then --execute --approved-sha256 matching the exact plan')
    if args.output:
        p = Path(args.output).expanduser()
        if p.exists() or p.is_symlink() or not p.parent.exists():
            raise Error('Choose a new private output file in an existing directory')
        skill = Path(__file__).resolve().parents[1]
        if skill in p.resolve().parents:
            raise Error('Runtime output must stay outside the skill')
    client = Client(url, credential(config)); client.initialize()
    me = identity(client, config.get('expected_email'), required=write)
    if args.command == 'doctor':
        return {'ok': True, **me, 'tool_count': len(client.tools()), 'business_write': False}
    tools = client.tools()
    if args.command == 'tools':
        found = [t for t in tools if not args.tool or t['name'] == args.tool]
        if args.tool and not found:
            raise Error('Requested tool is not exposed by this server')
        return {'ok': True, 'tools': found}
    found = [t for t in tools if t['name'] == args.tool]
    if len(found) != 1 or not re.fullmatch(r'[A-Za-z0-9_]{1,120}', args.tool):
        raise Error('Requested tool is missing or ambiguous')
    schema = found[0].get('inputSchema', {})
    if set(schema.get('required', [])) - set(arguments):
        raise Error('Required tool arguments missing; inspect its live schema')
    if schema.get('additionalProperties') is False and set(arguments)-set(schema.get('properties', {})):
        raise Error('Unknown tool arguments; inspect its live schema')
    intent = None
    if write:
        folder = Path(config.get('state_dir', str(Path.home()/'.local/state/webex-skill'))).expanduser()
        folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        st = folder.stat()
        if st.st_uid != os.getuid() or st.st_mode & 0o077:
            raise Error('Write journal directory must be owned and mode 0700')
        key = hashlib.sha256((sha+'\n'+args.operation_key).encode()).hexdigest()
        intent = folder/(key+'.json')
        try:
            private_save(intent, {'tool': args.tool, 'arguments_sha256': sha, 'outcome': 'dispatch_intent; reconcile before repetition'})
        except FileExistsError:
            raise Error('Existing write intent; reconcile it instead of replaying this operation') from None
    result = client.call(args.tool, arguments)
    ok = not result.get('isError', False)
    if intent:
        # Keep the intent for replay protection. Outcome files contain no business payload.
        private_save(str(intent)+'.outcome', {'tool': args.tool, 'responded': True, 'is_error': not ok})
    if args.output:
        private_save(args.output, {'ok': ok, 'tool': args.tool, 'result': result})
    if args.summary:
        data = payload(result)
        lists = {key: len(value) for key, value in data.items() if isinstance(value, list)} if isinstance(data, dict) else {}
        items = data.get('items') if isinstance(data, dict) else data if isinstance(data, list) else None
        return {'ok': ok, 'tool': args.tool, 'count': len(items) if isinstance(items, list) else None,
                'list_counts': lists, 'keys': list(data) if isinstance(data, dict) else [],
                'content_omitted': True, 'output': args.output}
    return {'ok': ok, 'tool': args.tool, 'result': result}


if __name__ == '__main__':
    try:
        answer = main()
        print(json.dumps(answer, indent=2, ensure_ascii=False))
        sys.exit(0 if answer.get('ok') else 1)
    except (Error, OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(json.dumps({'ok': False, 'error': str(exc) if isinstance(exc, Error) else type(exc).__name__}))
        sys.exit(1)

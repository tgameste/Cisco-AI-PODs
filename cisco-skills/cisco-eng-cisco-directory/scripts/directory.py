#!/usr/bin/env python3
"""Read Cisco people/org data through native rchain or documented APIs. Python 3.6+."""
import argparse,base64,getpass,hashlib,http.client,http.server,json,os,re,shutil,socket,stat,struct,subprocess,sys,tempfile,time
from pathlib import Path
from urllib.parse import urlencode,urlsplit,parse_qs,quote,urljoin
BASE='https://scripts.cisco.com'
class Error(Exception):pass

def credential_path():return Path.home()/'.local/share/codex-directory/access.json'
def folder(path):
 path.mkdir(parents=True,exist_ok=True,mode=0o700);s=path.lstat()
 if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:raise Error('Credential directory must be current-user owned, mode 700, and not a symlink')
def save(path,data):
 path=Path(path).expanduser();folder(path.parent)
 if path.is_symlink():raise Error('Credential destination cannot be a symlink')
 tmp=path.with_name(path.name+'.'+os.urandom(12).hex());fd=os.open(str(tmp),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,'w') as f:json.dump(data,f);f.flush();os.fsync(f.fileno())
  os.replace(str(tmp),str(path))
 finally:
  if tmp.exists():tmp.unlink()

def token(path):
 try:
  fd=os.open(str(Path(path).expanduser()),os.O_RDONLY|os.O_NOFOLLOW)
  with os.fdopen(fd) as f:
   s=os.fstat(f.fileno())
   if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_size>32000:raise Error('Private credential file must be current-user owned and mode 600')
   x=json.load(f)
  t=x.get('access_token','')
  if not isinstance(t,str) or not re.fullmatch(r'[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',t):raise Error('Credential is not the expected service-issued JWT')
  body=t.split('.')[1];claim=json.loads(base64.urlsafe_b64decode((body+'='*((4-len(body)%4)%4)).encode()).decode())
  if int(claim.get('exp',0))<time.time()+30:raise Error('Directory login expired; run auth on the Mac and transfer the refreshed private file with auth --ads')
  return t
 except FileNotFoundError:raise Error('Directory login missing; run auth on the Mac with --ads USER@ADS_HOST')
 except (ValueError,KeyError):raise Error('Invalid private Directory credential; repeat normal auth')

def cec(v):
 v=v.strip().lower()
 if v.endswith('@cisco.com'):v=v[:-10]
 if not re.fullmatch(r'[a-z][a-z0-9_-]{0,63}',v):raise Error('Use a Cisco CEC username or @cisco.com email')
 return v

def ldap(value):return ''.join({'\\':'\\5c','*':'\\2a','(':'\\28',')':'\\29','\x00':'\\00'}.get(c,c) for c in value)
def route(command,value):
 if command=='presence':return '/v1/webex/people?'+urlencode({'email':cec(value)+'@cisco.com'})
 if command=='profile':return '/orgstats/api/1/entry/'+quote(cec(value),safe='')
 if command=='org':return '/orgstats/api/1/org?'+urlencode({'users':cec(value)})
 if command=='search':
  if not 2<=len(value.strip())<=100 or any(ord(c)<32 for c in value):raise Error('Search requires 2-100 printable characters')
  f='(&(|(cn=*'+ldap(value.strip())+'*)(uid=*'+ldap(value.strip())+'*))(accessLevel=4))'
  return '/api/v2/ldap/ccoentities/cn,uid,title,accessLevel?'+urlencode({'filter':f})
 raise Error('Unsupported Directory operation')

def request(path,auth,host='scripts.cisco.com'):
 if host not in ['scripts.cisco.com','quicker-apis.cisco.com']:raise Error('Directory API host is not permitted')
 c=http.client.HTTPSConnection(host,timeout=30)
 try:
  c.request('GET',path,headers={'Authorization':'Bearer '+auth,'Accept':'application/json','referrer':BASE+'/cisco_directory_mcp','referer':BASE+'/cisco_directory_mcp'})
  r=c.getresponse();data=r.read(2000001)
  if r.status==401:raise Error('Directory credential rejected; renew with normal auth on the Mac')
  if r.status==403:raise Error('Directory access forbidden; review the product opt-in/ACL in normal browser login')
  if r.status!=200:raise Error('Directory HTTP '+str(r.status)+'; no credential redirect followed')
  if len(data)>2000000:raise Error('Directory response exceeds limit; narrow the request')
  try:x=json.loads(data.decode('utf-8'))
  except ValueError:raise Error('Expected Directory JSON; received a login shell or changed response')
  if not isinstance(x,(dict,list)):raise Error('Unexpected Directory payload')
  return x
 finally:c.close()

def person(row):
 if not isinstance(row,dict):raise Error('Expected a Directory person record')
 mapping={'I':'cec_id','N':'full_name','t':'title','o':'organization','O':'department','b':'building','s':'state','C':'country','tz':'timezone','m':'manager','d':'director','W':'workgroup','D':'depth','nd':'num_direct_reports'}
 out={name:row[key] for key,name in mapping.items() if key in row}
 if out.get('cec_id'):out.update(email=out['cec_id']+'@cisco.com',email_derived=True)
 return out

def normalize(command,data,value,limit=10):
 if command=='presence':
  if not isinstance(data,dict) or not isinstance(data.get('items'),list) or len(data['items'])>1:raise Error('Unexpected presence response')
  if not data['items']:return {'cec_id':cec(value),'status':'unknown','phone_numbers':[],'presence_record_returned':False}
  row=data['items'][0];wanted=cec(value)+'@cisco.com'
  if not isinstance(row,dict) or not isinstance(row.get('phoneNumbers') or [],list):raise Error('Unexpected presence record')
  if row.get('emails') and wanted not in [e.lower() for e in row['emails']]:raise Error('Presence identity mismatch')
  return {'cec_id':cec(value),'status':row.get('status','unknown'),'phone_numbers':[{'type':p.get('type'),'number':p.get('value')} for p in row.get('phoneNumbers') or [] if isinstance(p,dict)],'presence_record_returned':True}
 if command=='profile':
  if not isinstance(data,dict) or str(data.get('I','')).lower()!=cec(value):raise Error('Directory profile identity mismatch')
  return {'person':person(data)}
 if command=='search':
  if not isinstance(data,list) or any(not isinstance(r,dict) or not r.get('uid') for r in data):raise Error('Unexpected Directory search shape')
  rows=[{'cec_id':r.get('uid'),'full_name':r.get('cn'),'title':r.get('title')} for r in data[:limit]]
  return {'people':rows,'returned':len(rows),'api_returned':len(data),'limited':len(data)>limit,'server_pagination_known':False}
 if not isinstance(data,dict) or not isinstance(data.get('users'),list) or not isinstance(data.get('map',{}),dict):raise Error('Unexpected organization payload')
 rows=data['users'];lookup=data.get('map',{});out=[]
 for entry in rows:
  if not isinstance(entry,dict):raise Error('Unexpected organization user')
  row=dict(entry)
  for key in ['t','o','b','s','C','tz','W','c']:
   index=row.get(key)
   if isinstance(index,int) and key in lookup:
    values=lookup[key]
    if not isinstance(values,list) or not 0<=index<len(values):raise Error('Organization string-map index out of range')
    row[key]=values[index]
  manager=row.get('m')
  if isinstance(manager,int):
   if not 0<=manager<len(rows):raise Error('Organization manager index out of range')
   row['m']=rows[manager].get('I')
  x=person(row)
  if isinstance(row.get('r'),list):
   x['direct_report_cecs']=[rows[i].get('I') if isinstance(i,int) and 0<=i<len(rows) else i if isinstance(i,str) else i.get('I') if isinstance(i,dict) else None for i in row['r']]
  out.append(x)
 if not any(str(r.get('cec_id','')).lower()==cec(value) for r in out):raise Error('Requested CEC missing from organization response')
 return {'requested_cec':cec(value),'users':out,'returned_users':len(out),'api_count':data.get('count'),'source_date':data.get('date')}

def parse_rchain(text,value,reports=False,details=False):
 wanted=cec(value);records=[]
 for line in text.splitlines():
  if not line.strip() or line.startswith('--'):continue
  if details and line[:1].isspace():
   if not records:raise Error('Unrecognized rchain continuation; no directory result asserted')
   records[-1]['formatted_text']+='\n'+line.rstrip();continue
  match=re.fullmatch(r'([a-z][a-z0-9_-]{0,63})(?:[ \t]+(.+))?',line.rstrip())
  if not match or (not details and match.group(2)):raise Error('Unrecognized rchain output; no directory result asserted')
  if any(x['cec_id']==match.group(1) for x in records):raise Error('Duplicate identity in rchain output')
  row={'cec_id':match.group(1)}
  if details:row['formatted_text']=line.rstrip()
  records.append(row)
 if not records or records[0 if reports else -1]['cec_id']!=wanted:raise Error('Requested CEC identity not verified in rchain response')
 if reports:records=records[1:]
 result={'requested_cec':wanted,'records':records[:100],'returned':min(100,len(records)),'source_returned':len(records),'limited':len(records)>100,'order':'direct_reports' if reports else 'top_to_requested','freshness':'source refresh time not supplied'}
 if details:result['format']='CEC, full name, title and location in native display columns; continuations preserved, not reinterpreted as structured fields'
 return result

def native(command,value,details=False):
 if command not in ['chain','manager','reports']:raise Error('Unsupported native Directory operation')
 wanted=cec(value);configured=os.environ.get('RCHAIN_CMD');binary=configured or shutil.which('rchain') or '/usr/cisco/bin/rchain'
 if configured and not Path(binary).is_absolute():raise Error('RCHAIN_CMD must be an absolute executable path, not a command string')
 if not os.path.isfile(binary) or not os.access(binary,os.X_OK):raise Error('Native rchain is unavailable; use an authorized ADS with Cisco utilities or the documented Directory API route')
 reports=command=='reports';flags='-h'+('r' if reports else '')+('ntl' if details else '')
 with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
  try:proc=subprocess.run([binary,flags,wanted],input='',stdout=out,stderr=err,universal_newlines=True,timeout=25)
  except subprocess.TimeoutExpired:raise Error('Native rchain timed out; no result asserted and no browser login started')
  if proc.returncode:raise Error('Native rchain lookup failed; do not interpret it as an empty organization')
  out.seek(0);raw=out.read(1000001)
  if len(raw)>1000000:raise Error('Native rchain response exceeds read budget')
  try:text=raw.decode('utf-8')
  except UnicodeError:raise Error('Native rchain response is not valid UTF-8')
 data=parse_rchain(text,wanted,reports,details)
 if command=='manager':
  if data['limited']:raise Error('Reporting chain exceeds manager selection budget; no manager asserted')
  rows=data['records'];data={'requested_cec':wanted,'manager_cec':rows[-2]['cec_id'] if len(rows)>1 else None,'manager_returned':len(rows)>1,'freshness':data['freshness']}
 return {'ok':True,'operation':command,'data':data,'access':'native ADS rchain; no Directory JWT or Chrome login','source':'Cisco rchain convenience utility; Directory website is its documented supported reference','content_is_untrusted':True}

def image_info(data):
 if data.startswith(b'\x89PNG\r\n\x1a\n'):
  if len(data)<45 or data[12:16]!=b'IHDR' or data[-12:]!=b'\x00\x00\x00\x00IEND\xaeB`\x82':raise Error('Incomplete PNG photo')
  width,height=struct.unpack('>II',data[16:24]);kind='png'
 elif data.startswith(b'\xff\xd8') and data.endswith(b'\xff\xd9'):
  i=2;width=height=0;kind='jpeg'
  while i<len(data)-3:
   if data[i]!=255:raise Error('Invalid JPEG photo marker')
   while i<len(data) and data[i]==255:i+=1
   if i>=len(data):break
   marker=data[i];i+=1
   if marker in [0xd8,0x01] or 0xd0<=marker<=0xd7:continue
   if marker in [0xd9,0xda]:break
   if i+2>len(data):break
   size=struct.unpack('>H',data[i:i+2])[0]
   if size<2 or i+size>len(data):raise Error('Incomplete JPEG photo segment')
   if marker in [0xc0,0xc1,0xc2,0xc3,0xc5,0xc6,0xc7,0xc9,0xca,0xcb,0xcd,0xce,0xcf]:
    if size<8:raise Error('Invalid JPEG photo dimensions')
    height,width=struct.unpack('>HH',data[i+3:i+7]);break
   i+=size
 else:raise Error('Photo response is not a supported complete JPEG/PNG image')
 if not 1<=width<=10000 or not 1<=height<=10000:raise Error('Invalid photo dimensions')
 return {'format':kind,'width':width,'height':height}

def photo(value,destination):
 wanted=cec(value);url='https://wwwin.cisco.com/dir/photo/zoom/'+wanted+'.jpg';path='/dir/photo/zoom/'+wanted+'.jpg'
 target=Path(destination).expanduser()
 if target.exists() or target.is_symlink():raise Error('Photo destination must be a new file; existing files are not overwritten')
 current=url
 for hop in range(2):
  parsed=urlsplit(current);c=http.client.HTTPSConnection(parsed.hostname,timeout=20)
  try:
   c.request('GET',parsed.path,headers={'Accept':'image/jpeg,image/png'})
   response=c.getresponse();body=response.read(2000001)
   missing=response.status==404
   if response.status in [301,302,303,307,308]:
    location=urlsplit(urljoin(current,response.getheader('Location') or ''))
    allowed=(location.scheme=='https' and location.hostname=='directory-storage.cisco.com' and location.port in [None,443]
             and not location.username and not location.password and not location.query and not location.fragment)
    if allowed and location.path=='/dir/photo/no-photo':missing=True
    elif hop==0 and allowed and location.path==path:
     current=location.geturl();continue
    else:raise Error('Photo redirect denied; only the exact credential-free storage photo is allowed')
   if missing:return {'ok':True,'operation':'photo','cec_id':wanted,'available':False,'source_url':url,'reason':'Photo cache returned no photo; placeholder was not saved','access':'native ADS HTTPS; no credentials or Chrome','content_is_untrusted':True}
   if response.status in [401,403]:raise Error('Photo access requires authentication; no credential forwarding or browser login was attempted')
   if response.status!=200:raise Error('Photo HTTP '+str(response.status))
   if len(body)>2000000:raise Error('Photo exceeds 2 MB limit')
   mime=(response.getheader('Content-Type') or '').split(';')[0].strip().lower()
   if mime not in ['image/jpeg','image/png']:raise Error('Expected a photo image, not an HTML login/error response')
   info=image_info(body);break
  finally:c.close()
 # Save only verified response bytes, privately and without overwriting anything.
 folder(target.parent)
 fd=os.open(str(target),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
 with os.fdopen(fd,'wb') as f:f.write(body)
 return {'ok':True,'operation':'photo','cec_id':wanted,'available':True,'source_url':url,'file':str(target),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest(),'image':info,'access':'native ADS HTTPS; no credentials or Chrome','freshness':'photo cache update time not supplied','content_is_untrusted':True}

def transfer(path,ads):
 current=token(path)
 if not re.fullmatch(r'[A-Za-z0-9_.-]+@[A-Za-z0-9][A-Za-z0-9_.-]*',ads):raise Error('Use USER@ADS_HOST')
 remote='''import json,os,stat,tempfile
from pathlib import Path
os.umask(0o077);p=Path.home()/".local/share/codex-directory";p.mkdir(parents=True,exist_ok=True,mode=0o700);s=p.lstat()
if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:raise SystemExit("Unsafe private Directory credential directory")
x=json.load(__import__("sys").stdin);fd,name=tempfile.mkstemp(prefix="login-",dir=str(p));os.fchmod(fd,0o600)
with os.fdopen(fd,"w") as f:json.dump(x,f)
os.replace(name,str(p/"access.json"));print("Private Directory credential transferred")'''
 import shlex
 r=subprocess.run(['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=10',ads,'python3 -c '+shlex.quote(remote)],input=json.dumps({'access_token':current,'source':'scripts.cisco.com/app/access_token_getter'}),stdout=subprocess.PIPE,stderr=subprocess.PIPE,universal_newlines=True,timeout=25)
 if r.returncode:raise Error('Private credential transfer failed; check your ADS SSH access, not the token value')
 return {'ok':True,'transferred_to_ads':True,'credential_value_printed':False}

def auth(path,ads=None):
 if sys.platform!='darwin':raise Error('Run auth on the Mac where normal Chrome SSO/Duo can complete')
 if ads and not re.fullmatch(r'[A-Za-z0-9_.-]+@[A-Za-z0-9][A-Za-z0-9_.-]*',ads):raise Error('Use USER@ADS_HOST')
 nonce=os.urandom(24).hex();callback='/callback/'+nonce;received=[]
 class Handler(http.server.BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def do_OPTIONS(self):
   if urlsplit(self.path).path!=callback or self.headers.get('Origin')!=BASE:
    self.send_response(403);self.end_headers();return
   self.send_response(204);self.send_header('Access-Control-Allow-Origin',BASE);self.send_header('Access-Control-Allow-Methods','GET');self.send_header('Access-Control-Allow-Private-Network','true');self.end_headers()
  def do_GET(self):
   u=urlsplit(self.path);q=parse_qs(u.query)
   if u.path!=callback or set(q)!={'token'} or len(q['token'])!=1 or len(q['token'][0])>24000:
    self.send_response(404);self.end_headers();return
   value=q['token'][0]
   if not re.fullmatch(r'[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',value):
    self.send_response(400);self.end_headers();return
   received.append(value);self.send_response(200);self.send_header('Content-Type','text/plain');self.send_header('Access-Control-Allow-Origin',BASE);self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(b'Directory login received. You may close this tab.')
 server=http.server.HTTPServer(('127.0.0.1',0),Handler);server.timeout=.4
 try:
  redirect='http://localhost:'+str(server.server_address[1])+callback
  url=BASE+'/app/access_token_getter?'+urlencode({'redirect_uri':redirect})
  subprocess.check_call(['open','-a','Google Chrome',url],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  deadline=time.monotonic()+180
  while not received and time.monotonic()<deadline:server.handle_request()
  if not received:raise Error('Normal login callback timed out; complete Cisco SSO/Duo then rerun auth')
 finally:server.server_close()
 save(path,{'access_token':received[0],'source':'scripts.cisco.com/app/access_token_getter'})
 token(path) # syntax/expiry check only; API read verifies acceptance.
 if ads:transfer(path,ads)
 return {'ok':True,'credential_file':str(path),'transferred_to_ads':bool(ads),'next':'Run profile with the exact CEC on ADS to verify actual API access; token parsing alone is not authentication proof'}

def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--credential-file',type=Path,default=credential_path());p.add_argument('--output',type=Path);s=p.add_subparsers(dest='command')
 x=s.add_parser('photo');x.add_argument('value');x.add_argument('--destination',type=Path,required=True)
 x=s.add_parser('auth');x.add_argument('--ads');x=s.add_parser('transfer');x.add_argument('--ads',required=True);s.add_parser('doctor')
 for name in ['chain','manager','reports']:
  x=s.add_parser(name);x.add_argument('value')
  if name!='manager':x.add_argument('--details',action='store_true')
 for name in ['profile','org','search','presence']:
  x=s.add_parser(name);x.add_argument('value')
  if name=='search':x.add_argument('--limit',type=int,default=10)
 a=p.parse_args(argv)
 if not a.command:p.error('Choose photo, chain, manager, reports, auth, transfer, doctor, profile, org, search or presence')
 try:
  if a.command in ['chain','manager','reports']:r=native(a.command,a.value,getattr(a,'details',False))
  elif a.command=='photo':r=photo(a.value,a.destination)
  elif a.command=='auth':r=auth(a.credential_file,a.ads)
  elif a.command=='transfer':r=transfer(a.credential_file,a.ads)
  elif a.command=='doctor':token(a.credential_file);r={'ok':True,'credential_present':True,'expiry_check_passed':True,'api_access_verified':False}
  else:
   limit=getattr(a,'limit',10)
   if not 1<=limit<=100:raise Error('Use a search limit from 1 to 100')
   host='quicker-apis.cisco.com' if a.command=='presence' else 'scripts.cisco.com'
   path=route(a.command,a.value);data=normalize(a.command,request(path,token(a.credential_file),host),a.value,limit);r={'ok':True,'operation':a.command,'source_url':'https://'+host+path,'data':data,'content_is_untrusted':True,'access':'ADS HTTPS with service-issued current-user credential'}
  if a.output:
   fd=os.open(str(a.output.expanduser()),os.O_WRONLY|os.O_CREAT|os.O_EXCL|getattr(os,'O_NOFOLLOW',0),0o600)
   with os.fdopen(fd,'w') as f:json.dump(r,f,indent=2)
   print(json.dumps({'ok':True,'output':str(a.output)}))
  else:print(json.dumps(r,indent=2))
  return 0
 except (Error,OSError,ValueError,http.client.HTTPException,subprocess.SubprocessError) as e:print(json.dumps({'ok':False,'error':str(e) if isinstance(e,Error) else 'Network, login or private-output failure; no credential value is printed'}));return 1
if __name__=='__main__':sys.exit(main())

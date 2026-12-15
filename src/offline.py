"""Deny external network events in the Python workers. Not an OS firewall."""
import os,sys
for k in ['POWERSHELL_TELEMETRY_OPTOUT','DOTNET_CLI_TELEMETRY_OPTOUT','DO_NOT_TRACK','HF_HUB_OFFLINE']:
    os.environ[k]='1'
os.environ['OTEL_SDK_DISABLED']='true'
def guard(event,args):
    if event in ('socket.connect','socket.sendto','socket.getaddrinfo','socket.gethostbyname','socket.gethostbyaddr'):
        host=args[0] if event.startswith('socket.get') else args[1][0]
        if host not in ['127.0.0.1','::1','localhost',None]:
            raise PermissionError('offline policy')
sys.addaudithook(guard)

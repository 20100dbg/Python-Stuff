import subprocess

output = subprocess.check_output(['cmd','/c','whoami'])
print(output)


lhost = subprocess.check_output("ip -4 a show dev tun0|grep inet|cut -d ' ' -f 6|cut -d '/' -f 1", shell=True).decode().strip()
print(lhost)

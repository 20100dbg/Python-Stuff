import argparse
import datetime
import os
import platform
import random
import socket
import ssl
import stat
import threading
import time
from pathlib import Path

#I = bin
#A = ascii
#E = EBCDIC

class Client:
    def __init__(self, socket, address):
        self.socket = socket
        self.socket_data = None
        self.socket_data_ready = threading.Event()
        self.address = address
        self.current_dir = ""
        self.data_type = "A"
        self.thread = None
        self.auth = False
        self.listening = True



class SimpleFTP:

    def __init__(self, port=21, root_dir="data", login="anonymous", password="anonymous", tls=True, debug=False):

        self.debug = debug
        self.tls = tls
        self.print_debug(f"Starting FTP server on port {port}")

        if port < 1024 and os.getuid() != 0:
            self.print_debug(f"WARNING : trying to listen on port {port} with euid {os.getuid()}")


        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind(('0.0.0.0', port))
        self.server.listen(1)

        self.root_dir = os.path.abspath(root_dir)
        self.print_debug(f"Root dir is {self.root_dir}")
        
        self.valid_creds = [login, password]
        self.current_creds = ["", ""]

        self.clients = []
        self.listener()
        

    def start_data_listener(self, port, client):

        self.print_debug(f"Starting FTP-DATA server on port {port}")

        server_data = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_data.bind(('0.0.0.0', port))
        server_data.listen(1)

        client.socket_data, client_address = server_data.accept()
        self.print_debug(f"client socket data accepted")

        if self.tls:
            client.socket_data = self.set_tls(client.socket_data, False)

        client.socket_data_ready.set()

        while True:
            if not client.socket_data:
                break

        self.print_debug(f"Closed data socket")


    def print_debug(self, txt):
        if self.debug:
            print(txt)


    def is_port_in_use(self, port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('127.0.0.1', port)) == 0

    
    def set_tls(self, socket, do_handshake_on_connect=True):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);
        context.load_cert_chain('localhost.pem', 'localhost.key');
        socket = context.wrap_socket(socket, server_side=True, do_handshake_on_connect=do_handshake_on_connect);
        return socket


    def get_file_entry(self, current_path, entry):
        current_file = os.path.join(current_path, entry)

        file_info = os.stat(current_file)
        permissions = stat.filemode(file_info.st_mode)

        last_modification = datetime.datetime.fromtimestamp(file_info.st_mtime)
        last_modification = last_modification.strftime("%b %d %Y")

        return f"{permissions}\t{file_info.st_nlink}\t{file_info.st_uid}\t{file_info.st_gid}\t{file_info.st_size}\t{last_modification}\t{entry}\r\n"


    def handle(self, client, msg_received):

        self.print_debug(f"Received : {msg_received}")

        if " " in msg_received:
            cmd, arg = msg_received.split(' ', maxsplit=1)
        else:
            cmd = msg_received
            arg = None

        
        if cmd == "PBSZ":
            try:
                arg = int(arg)
            except ValueError:
                arg = 0

            client.socket.send(f"200 PBSZ set to {arg}.\n".encode())
            self.print_debug(f"200 PBSZ set to {arg}.\n".encode())
            return None
        
        elif cmd == "PROT":
            if arg == "P":
                client.socket.send("200 PROT now Private.\n".encode())
                self.print_debug("200 PROT now Private.\n".encode())
            return None

        elif cmd == "AUTH":
            if (arg == "TLS" or arg == "SSL") and self.tls:
                client.socket.send("234 Proceed with negotiation.\n".encode())
                self.print_debug("234 Proceed with negotiation.\n".encode())
                client.socket = self.set_tls(client.socket)
            else:
                client.socket.send("530 Please login with USER and PASS.\n".encode())
                self.print_debug("530 Please login with USER and PASS.\n".encode())
            return None

        elif cmd == "USER":
            self.current_creds[0] = arg
            client.socket.send("331 Please specify password.\n".encode())
            self.print_debug("331 Please specify password.\n".encode())
        
        elif cmd == "PASS":
            self.current_creds[1] = arg

            if self.valid_creds == ["anonymous", "anonymous"] or \
                (self.valid_creds[0] == self.current_creds[0] and \
                self.valid_creds[1] == self.current_creds[1]):
                client.socket.send("230 Login successful.\n".encode())
                self.print_debug(f"Login successful for {self.current_creds[0]}")
                self.auth = True

            else:
                client.send("530 Login incorrect.\n".encode())
                self.print_debug(f"Login incorrect for {self.current_creds[0]}")
        

        if cmd == "USER" or cmd == "PASS":
            return None



        if cmd == "SYST":
            client.socket.send(f"215 {platform.system()}\n".encode())
            self.print_debug(f"215 {platform.system()}\n".encode())


        elif cmd == "FEAT":
            client.socket.send("211-Features:\n".encode())
            client.socket.send(" EPSV\n".encode())
            client.socket.send(" PASV\n".encode())
            client.socket.send(" MDTM\n".encode())
            client.socket.send(" SIZE\n".encode())
            client.socket.send("211 End\n".encode())


        elif cmd == "EPSV":
            passive_port = random.randint(10000,65000)

            t = threading.Thread(target=self.start_data_listener,args=[passive_port, client])
            t.start()
            
            client.socket.send(f"229 Entering Extended Passive Mode (|||{passive_port}|)\n".encode())
            self.print_debug(f"229 Entering Extended Passive Mode (|||{passive_port}|)\n".encode())


        elif cmd == "PASV":
            passive_port = random.randint(10000,65000)

            t = threading.Thread(target=self.start_data_listener,args=[passive_port, client])
            t.start()

            local_ip = client.socket.getsockname()[0]
            p2 = passive_port % 256
            p1 = passive_port // 256

            client.socket.send(f"227 Entering Passive Mode ({local_ip.replace('.', ',')},{p1},{p2})\n".encode())
            self.print_debug(f"227 Entering Passive Mode ({local_ip.replace('.', ',')},{p1},{p2})\n".encode())


        elif cmd == "LIST":

            current_path = os.path.join(self.root_dir, client.current_dir)

            if os.path.isdir(current_path):

                client.socket.send(f"150 Here comes the directory listing.\n".encode())
                self.print_debug(f"150 Here comes the directory listing.\n".encode())
                client.socket_data_ready.wait()
                output = ""

                if arg and "a" in arg:
                    for entry in [".", ".."]:
                        output += self.get_file_entry(current_path, entry)

                for entry in os.scandir(current_path):
                    output += self.get_file_entry(current_path, entry.name)

                if arg and "l" in arg:
                    output = output.replace('\t', ' ' * 4)

                client.socket_data.send(output.encode())
                client.socket_data.close()
                client.socket_data = None
                client.socket_data_ready.clear()

                client.socket.send(f"226 Directory send OK.\n".encode())
                self.print_debug(f"226 Directory send OK.\n".encode())

            else:
                client.socket.send("550 Directory read failed : not found.\n".encode())
                self.print_debug("550 Directory read failed : not found.\n".encode())


        elif cmd == "NLST":

            current_path = os.path.join(self.root_dir, client.current_dir)

            if os.path.isdir(current_path):

                client.socket.send(f"150 Here comes the directory listing.\n".encode())
                self.print_debug(f"150 Here comes the directory listing.\n".encode())
                client.socket_data_ready.wait()
                output = ""

                for entry in os.scandir(current_path):
                    output += f"{entry.name}\r\n"

                client.socket_data.send(output.encode())
                client.socket_data.close()
                client.socket_data = None
                client.socket_data_ready.clear()
                client.socket.send(f"226 Directory send OK.\n".encode())
                self.print_debug(f"226 Directory send OK.\n".encode())
            
            else:
                client.socket.send("550 Directory read failed : not found.\n".encode())
                self.print_debug("550 Directory read failed : not found.\n".encode())


        elif cmd == "PWD":
            client.socket.send(f'257 "/{client.current_dir}" is the current directory\n'.encode())
            self.print_debug(f'257 "/{client.current_dir}" is the current directory\n'.encode())


        elif cmd == "CWD":

            new_path, new_dir = self.get_new_path(arg, client.current_dir)
            new_path = os.path.normpath(new_path)

            #Check if dir exists and force to stay in FTP root dir
            if os.path.isdir(new_path) and self.path_starts_with(self.root_dir, new_path):
                client.current_dir = new_dir

                client.socket.send("250 Directory successfully changed.\n".encode())
                self.print_debug("250 Directory successfully changed.\n".encode())
            else:
                client.socket.send("550 Failed to change directory.\n".encode())
                self.print_debug("550 Failed to change directory.\n".encode())


        elif cmd == "TYPE":

            client.data_type = arg
            
            if arg == "I":
                client.socket.send("200 Switching to Binary mode.\n".encode())
                self.print_debug("200 Switching to Binary mode.\n".encode())
            
            elif arg == "A":
                client.socket.send("200 Switching to ASCII mode.\n".encode())
                self.print_debug("200 Switching to ASCII mode.\n".encode())
            
            elif arg == "E":
                client.socket.send("200 Switching to EBCDIC mode.\n".encode())
                self.print_debug("200 Switching to EBCDIC mode.\n".encode())

        elif cmd == "SIZE":
            filepath, new_dir = self.get_new_path(arg, client.current_dir)

            if os.path.isfile(filepath):
                client.socket.send(f"212 {os.path.getsize(filepath)}\n".encode())
                self.print_debug(f"212 {os.path.getsize(filepath)}\n".encode())

            else:
                client.socket.send(f"550 Failed to open file.\n".encode())
                self.print_debug(f"550 Failed to open file.\n".encode())


        elif cmd == "MDTM":
            filepath, new_dir = self.get_new_path(arg, client.current_dir)

            file_info = os.stat(filepath)
            date_formated = datetime.datetime.fromtimestamp(file_info.st_mtime)
            date_formated = date_formated.strftime("%Y%m%d%H%M%S")

            client.socket.send(f"213 {date_formated}\n".encode())
            self.print_debug(f"213 {date_formated}\n".encode())


        elif cmd == "RETR":

            filepath, new_dir = self.get_new_path(arg, client.current_dir)
            filename = os.path.basename(filepath)

            if self.path_starts_with(self.root_dir, filepath):

                if os.path.isfile(filepath):

                    client.socket.send(f"150 Opening {client.data_type} mode data connection for {filename} ({os.path.getsize(filepath)} bytes).\n".encode())
                    self.print_debug(f"150 Opening {client.data_type} mode data connection for {filename} ({os.path.getsize(filepath)} bytes).\n".encode())
                    client.socket_data_ready.wait()

                    with open(filepath, 'rb') as f:
                        client.socket_data.send(f.read())
                        client.socket_data.close()
                        client.socket_data = None
                        client.socket_data_ready.clear()
                        client.socket.send("226 Transfer complete.\n".encode())
                        self.print_debug("226 Transfer complete.\n".encode())
                        
                else:
                    client.socket.send(f"550 Failed to open file.\n".encode())
                    self.print_debug(f"550 Failed to open file.\n".encode())

            else:
                client.socket.send("535 Failed security check. \n".encode())
                self.print_debug("535 Failed security check. \n".encode())


        elif cmd == "STOR":

            filepath, new_dir = self.get_new_path(arg, client.current_dir)
            #filename = os.path.basename(filepath)
            #dirpath = os.path.dirname(fullpath)

            if self.path_starts_with(self.root_dir, filepath):

                client.socket.send("150 Ok to send data.\n".encode())
                self.print_debug("150 Ok to send data.\n".encode())
                client.socket_data_ready.wait()

                with open(filepath, 'wb') as f:
                    while True:
                        data = client.socket_data.recv(1024)

                        f.write(data)
                        if not data:
                            break

                client.socket_data.close()
                client.socket_data = None
                client.socket_data_ready.clear()

                client.socket.send("226 Transfer complete.\n".encode())
                self.print_debug("226 Transfer complete.\n".encode())
            else:
                client.socket.send("535 Failed security check. \n".encode())
                self.print_debug("535 Failed security check. \n".encode())


        elif cmd == "QUIT":
            client.socket.send(f"221 Goodbye.\n".encode())
            self.print_debug(f"221 Goodbye.\n".encode())
            client.socket.close()

        elif cmd == "SITE":
            args = arg.split()
            self.print_debug(args)

            if args[0] == "CHMOD":
                mode = args[1]
                filepath, new_dir = self.get_new_path(args[2], client.current_dir)
                #self.print_debug(f"filepath {filepath}")
                #os.chmod(filepath, 0o644)

                client.socket.send(f"200 SITE CHMOD command ok.\n".encode())
                self.print_debug(f"200 SITE CHMOD command ok.\n".encode())

        else:
            client.socket.send(f"502 Command not implemented.\n".encode())
            self.print_debug(f"502 Command not implemented.\n".encode())



    def listener(self):
        listening = True

        while listening:

            try:
                client, client_address = self.server.accept()
                self.create_update_client(client, client_address)

            except KeyboardInterrupt as e:
                self.print_debug("KeyboardInterrupt")
                listening = False

        self.print_debug("Close server")
        self.server.close()


    def create_update_client(self, s, address):

        self.print_debug(f"create_update_client")
        
        idx = -1
        for i in range(len(self.clients)):
            if self.clients[i].address[0] == address[0]:
                idx = i

        if idx == -1:
            self.print_debug(f"client found")
            c = Client(s, address)
            self.clients.append(c)
            idx = len(self.clients) - 1
            self.print_debug(f"Connected to client: {address}")
        
        else:
            self.print_debug(f"Re-Connected to client: {address}")

            self.print_debug(f"{self.clients[idx].socket}")

            if self.clients[idx].socket:
                self.clients[idx].socket.shutdown(socket.SHUT_WR)
            self.clients[idx].socket.close()
            self.clients[idx].thread.join()
            
            self.print_debug(f"replace socket")
            self.clients[idx].address = address
            self.clients[idx].socket = s

        self.clients[idx].socket_data_ready.clear()
        
        self.clients[idx].thread = threading.Thread(target=self.client_handler,args=[self.clients[idx]])
        self.clients[idx].thread.start()

        self.clients[idx].socket.send("220 SimpleFTP 0.1\n".encode())
        self.print_debug("220 SimpleFTP 0.1\n".encode())


    def client_handler(self, client):

        while True:

            try:
                data = client.socket.recv(1024)

                if data:
                    data = data.decode('utf-8').strip()
                    self.handle(client, data)

                if data == "QUIT":
                    break

            except Exception as e:
                self.print_debug(f"Exception : {e}")
                self.print_debug("Close client")
                break


    def path_starts_with(self, parent_path, child_path):
        return True
        return child_path[:len(parent_path)] == parent_path


    def get_new_path(self, path, current_dir):
        if path[0] == "/":
            path = path[1:]
            new_path = os.path.join(self.root_dir, path)
            new_dir = path
        else:
            new_path = os.path.join(self.root_dir, current_dir, path)
            new_dir = os.path.join(current_dir, path)

        return new_path, new_dir


parser = argparse.ArgumentParser(description='')

group1 = parser.add_argument_group('Basic options')
group1.add_argument('-p', '--port', metavar='', type=int, default=21, required=False, help='Port to listen')
group1.add_argument('-r', '--root-dir', metavar='', default="data", required=False, help='FTP root directory, relative or absolute')
group1.add_argument('-l', '--login', metavar='', default="anonymous", required=False, help='Login')
group1.add_argument('-a', '--password', metavar='', default="anonymous", required=False, help='Password')
group1.add_argument('-s', '--tls', action='store_true', default=False, required=False, help='Enable TLS')
group1.add_argument('-d', '--debug', action='store_true', default=False, required=False, help='Output debug informations')
args = parser.parse_args()

ftp = SimpleFTP(port=args.port, root_dir=args.root_dir, login=args.login, password=args.password, tls=args.tls, debug=args.debug)

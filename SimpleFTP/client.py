import argparse
import os
import socket
import ssl
import threading
import time


class Ftp(object):

    def __init__(self, host="localhost", port=21, tls=True, debug=False):
        self.debug = debug
        self.tls = tls
        self.host = host

        self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.conn.settimeout(2)
        self.conn.connect((host, port))
        
        res = self.receive()
        self.print_debug(res)

    def print_debug(self, txt):
        if self.debug:
            print(txt)

    def login(self, login="anonymous", password="anonymous"):
        self.send(f"USER {login}")
        res = self.receive()
        self.print_debug(res)

        self.send(f"PASS {password}")
        res = self.receive()
        self.print_debug(res)

    def get_features(self):
        self.send("FEAT")
        res = self.receive()
        self.print_debug(res)

    def get_system(self):
        self.send("SYST")
        res = self.receive()
        self.print_debug(res)

    def request_epsv(self):
        self.send("EPSV")
        res = self.receive()
        self.print_debug(res)

        idx = res.find('|||') + 3
        idx2 = res.find('|', idx)
        return int(res[idx:idx2])


    def list(self):
        port = self.request_epsv()
        self.send("LIST")

        socket_data = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        socket_data.connect((self.host, port))
        listing = socket_data.recv(1024)
        socket_data.close()
        time.sleep(0.01)

        res = self.receive()
        self.print_debug(res)

        return listing

        
    def send_file(self, filepath):
        port = self.request_epsv()
        filename = os.path.basename(filepath)
        
        self.send(f"STOR {filename}")
        
        socket_data = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        socket_data.connect((self.host, port))
        with open(filepath, 'rb') as f:
            socket_data.send(f.read())
        socket_data.close()
        time.sleep(0.01)


    def download_file(self, filepath):
        port = self.request_epsv()
        filename = os.path.basename(filepath)
        
        self.send(f"RETR {filename}")
        
        socket_data = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        socket_data.connect((self.host, port))
        with open(filepath, 'wb') as f:
            f.write(socket_data.recv(1024))
        socket_data.close()
        time.sleep(0.01)

        

    def open_data_socket(self, port, data_to_send=None, received_data=True):
        socket_data = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        socket_data.connect((self.host, port))
        
        if data_to_send:
            socket_data.send(data_to_send)

        if received_data:
            received_data = socket.recv(1024)
        
        return received_data


    def close(self):
        self.send("QUIT")
        res = self.receive()
        self.print_debug(res)
        
    def send(self, txt):
        self.print_debug(f"Sending {txt}")
        self.conn.send((txt + "\n").encode())

    def receive(self):
        try:
            data = self.conn.recv(1024)
            if data:
                return data.decode('utf-8').strip()
        except Exception as e:
            return None


parser = argparse.ArgumentParser(description='')

group1 = parser.add_argument_group('Basic options')
group1.add_argument('-i', '--host', metavar='', default='localhost', required=False, help='Host to connect')
group1.add_argument('-p', '--port', metavar='', type=int, default=21, required=False, help='Port to connect')
group1.add_argument('-l', '--login', metavar='', default="anonymous", required=False, help='Login')
group1.add_argument('-a', '--password', metavar='', default="anonymous", required=False, help='Password')
group1.add_argument('-s', '--tls', action='store_true', default=True, required=False, help='Enable TLS')
group1.add_argument('-d', '--debug', action='store_true', default=False, required=False, help='Output debug informations')
args = parser.parse_args()


ftp = Ftp(host=args.host, port=args.port, tls=False, debug=True)
ftp.login(login=args.login, password=args.password)

res = ftp.list()
print(res.decode())

#ftp.send_file('')
#ftp.download_file('')


ftp.close()
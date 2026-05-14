import socket
import threading
import time

class Ping(object):
    def __init__(self, timestamp):
        self.timestamp = timestamp
        self.got_response = False
        

class Irc(object):

    def __init__(self, host, port):
        self.debug = True
        #self.ping = Ping()

        self.conn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.conn.connect((host, port))
        self.conn.settimeout(3)

        self.t = threading.Thread(target=self.receive,args=[])
        self.t.start()

    def send(self, data):
        self.print_debug(f"Sending {data}")
        self.conn.send((data + "\n").encode())

    def receive(self):
        while True:
            try:
                data = self.conn.recv(1024)
                if data:
                    self.extract_msg(data.decode('utf-8').strip())
            except Exception as e:
                self.print_debug(e)

    def print_debug(self, txt):
        if self.debug:
            print(txt)

    def extract_msg(self, txt):
        self.print_debug(txt)

        words = txt.split(' ')

        if words[0] == "PING":
            cmd = "PONG " + words[1]
            self.send(cmd)

            self.t = threading.Thread(target=self.ping_loop,args=[])
            self.t.start()

    def ping_loop(self):
        while True:
            time.sleep(2)
            self.ping_msg()

    def list(self):
        cmd = f"LIST"
        self.send(cmd)

    def join(self, channel):
        cmd = f"JOIN {channel}"
        self.send(cmd)

    def user_msg(self, username, hostname, servername, realname):
        cmd = f"USER {username} {hostname} {servername} {realname}"
        self.send(cmd)
        #USER marty * irc.freenode.net :marty

    def nick_msg(self, username):
        cmd = f"NICK {username}"
        self.send(cmd)
        #NICK marty

    def ping_msg(self):
        cmd = f"PING {int(time.time())}"
        self.send(cmd)

    def status_away(self, message):
        cmd = f"AWAY {message}"
        self.send(cmd)


"""
<message>  ::= [':' <prefix> <SPACE> ] <command> <params> <crlf>
<prefix>   ::= <servername> | <nick> [ '!' <user> ] [ '@' <host> ]
<command>  ::= <letter> { <letter> } | <number> <number> <number>
<SPACE>    ::= ' ' { ' ' }
<params>   ::= <SPACE> [ ':' <trailing> | <middle> <params> ]

<middle>   ::= <Any *non-empty* sequence of octets not including SPACE
               or NUL or CR or LF, the first of which may not be ':'>
<trailing> ::= <Any, possibly *empty*, sequence of octets not including
                 NUL or CR or LF>

<crlf>     ::= CR LF
"""


server = "irc.freenode.net"
port = 6667

irc = Irc(server, port)
pseudo = "marty"

time.sleep(0.3)
irc.user_msg(pseudo, "*", server, pseudo)
time.sleep(0.3)
irc.nick_msg(pseudo)

#USER marty * irc.freenode.net :marty

while True:
    cmd = input("> ")
    irc.send(cmd)
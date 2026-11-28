# Milestone 2 - Stage 1: a simple chat client using sockets.

import socket

HOST = "127.0.0.1"
PORT = 5050


def main():
    username = input("Username: ")
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((HOST, PORT))
    reader = client_socket.makefile("r", encoding="utf-8")

    client_socket.sendall((username + "\n").encode("utf-8"))
    print(reader.readline().strip())

    while True:
        message = input("> ")
        if message == "/quit":
            break
        client_socket.sendall((message + "\n").encode("utf-8"))
        print(reader.readline().strip())

    client_socket.close()


if __name__ == "__main__":
    main()

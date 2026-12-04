# Milestone 2 - Stage 1: a simple chat server using sockets.
# It accepts one client at a time and sends back every message it gets.

import socket

HOST = "127.0.0.1"
PORT = 5050


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print("Server is running on", HOST, PORT)

    while True:
        client_socket, address = server.accept()
        print("New client:", address)
        reader = client_socket.makefile("r", encoding="utf-8")

        # The first line the client sends is its username
        username = reader.readline().strip()
        client_socket.sendall(("Welcome " + username + "\n").encode("utf-8"))

        # Every next line is a chat message
        for line in reader:
            message = line.strip()
            if message == "":
                continue
            print(username + ": " + message)
            client_socket.sendall((username + ": " + message + "\n").encode("utf-8"))

        print(username, "left")
        client_socket.close()


if __name__ == "__main__":
    main()

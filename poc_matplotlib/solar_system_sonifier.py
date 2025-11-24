from pythonosc.dispatcher import Dispatcher
from pythonosc import osc_server

def print_orbit_data(address, *args):
    """Handler for orbital data messages."""
    print(f"Received {address}: {args}")

def default_handler(address, *args):
    print(f"DEFAULT {address}: {args}")

if __name__ == "__main__":
    ip = "127.0.0.1"
    port = 5005

    dispatcher = Dispatcher()
    dispatcher.map("/orbit/*", print_orbit_data)
    dispatcher.set_default_handler(default_handler)

    server = osc_server.ThreadingOSCUDPServer((ip, port), dispatcher)
    print(f"Serving on {server.server_address}")
    print("Press Ctrl+C to stop server")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
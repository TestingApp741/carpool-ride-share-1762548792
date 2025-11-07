from flask import Flask, jsonify, send_from_directory, request
from pathlib import Path
import os
import sys
import argparse
import socket
import logging

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)

# Configure JSON responses to ensure consistent content type and encoding
app.config['JSONIFY_PRETTYPRINT_REGULAR'] = False
app.config['JSON_SORT_KEYS'] = False


@app.route("/")
def serve_smoke_test():
    """
    Serve the smoke-test HTML file to verify UI rendering without static folders.
    """
    base_dir = Path(__file__).resolve().parent
    filename = "test_index.html"
    file_path = base_dir / filename
    if not file_path.is_file():
        return (
            "<h1>Smoke Test HTML Not Found</h1>"
            "<p>Please ensure 'test_index.html' exists in the application directory.</p>",
            404,
        )
    return send_from_directory(str(base_dir), filename)


@app.route("/api/health", methods=["GET"])
def health_check():
    """
    Health check endpoint for automated monitoring.
    Returns JSON with status 'ok'.
    """
    return jsonify({"status": "ok"}), 200


def find_free_port():
    """
    Find a free port on localhost by binding to port 0.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("", 0))
        return s.getsockname()[1]


def parse_cli_args():
    """
    Parse command line arguments for host and port.
    """
    parser = argparse.ArgumentParser(description="Run the Carpool Flask server.")
    parser.add_argument(
        "--host",
        type=str,
        default=None,
        help="Host IP address to listen on (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port number to listen on (default: env PREVIEW_SERVER_PORT or PORT or random free port)",
    )
    args, unknown = parser.parse_known_args()
    return args.host, args.port


def get_server_config():
    """
    Determine host and port configuration for the Flask server.
    Priority:
    1. CLI arguments
    2. Environment variables PREVIEW_SERVER_PORT or PORT
    3. Defaults: host=0.0.0.0, port=random free port
    """
    host_cli, port_cli = parse_cli_args()

    host = host_cli if host_cli else "0.0.0.0"

    env_port = None
    for env_var in ("PREVIEW_SERVER_PORT", "PORT"):
        val = os.getenv(env_var)
        if val and val.isdigit():
            env_port = int(val)
            break

    port = port_cli or env_port or find_free_port()

    return host, port


def configure_logging():
    """
    Configure logging for the application.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


if __name__ == "__main__":
    configure_logging()
    host, port = get_server_config()
    app.logger.info(f"Starting server on {host}:{port} (debug=False)")
    # Critical: debug=False to avoid multiprocessing semaphore leaks
    app.run(host=host, port=port, debug=False)
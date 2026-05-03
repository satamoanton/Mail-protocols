#!/bin/bash
# Bash script to start all mail servers on Linux/Mac
# Opens each server in its own terminal or background

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
NO_GUI=false

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --no-gui)
            NO_GUI=true
            shift
            ;;
        --help)
            echo "Usage: ./start_servers.sh [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --no-gui    Don't start the GUI client"
            echo "  --help      Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

echo ""
echo "============================="
echo "Starting Mail Servers..."
echo "============================="
echo ""

# Check if we can use gnome-terminal or xterm
if command -v gnome-terminal &> /dev/null; then
    TERMINAL_CMD="gnome-terminal --"
elif command -v xterm &> /dev/null; then
    TERMINAL_CMD="xterm -e"
elif command -v konsole &> /dev/null; then
    TERMINAL_CMD="konsole -e"
else
    # Fallback: just run in background
    TERMINAL_CMD=""
fi

# Function to start a server
start_server() {
    local server_name=$1
    local script_file=$2
    
    echo "Starting $server_name..."
    
    if [ -z "$TERMINAL_CMD" ]; then
        # No terminal available, run in background
        cd "$SCRIPT_DIR"
        python "$script_file" &
    else
        # Use available terminal
        $TERMINAL_CMD bash -c "cd '$SCRIPT_DIR' && python '$script_file'; bash" &
    fi
    
    sleep 1
}

# Start all servers
start_server "SMTP Server (port 2525)" "smtp_server.py"
start_server "POP3 Server (port 1110)" "pop3_server.py"
start_server "IMAP Server (port 1143)" "imap_server.py"

# Start GUI if not disabled
if [ "$NO_GUI" = false ]; then
    echo "Starting Mail Client GUI..."
    if [ -z "$TERMINAL_CMD" ]; then
        cd "$SCRIPT_DIR"
        python "mail_client_gui.py" &
    else
        $TERMINAL_CMD bash -c "cd '$SCRIPT_DIR' && python 'mail_client_gui.py'; bash" &
    fi
fi

echo ""
echo "============================="
echo "All servers started!"
echo "============================="
echo ""
echo "Server Information:"
echo "  SMTP Server: localhost:2525"
echo "  POP3 Server: localhost:1110"
echo "  IMAP Server: localhost:1143"
echo ""
echo "Default Credentials:"
echo "  Username: testuser@example.com"
echo "  Password: password"
echo ""

if [ "$NO_GUI" = false ]; then
    echo "GUI client should open in a new window"
else
    echo "GUI client not started (use without --no-gui flag to start it)"
fi

echo ""
echo "All servers are running in the background."
echo "Use 'pkill -f smtp_server.py' to stop SMTP, etc."
echo ""

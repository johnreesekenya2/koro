# JOHN REEESE FTECH - Subdomain Scanner

## Overview

A Python-based command-line tool for discovering ALL subdomains of a given domain. The scanner tests subdomains from a wordlist and reports real HTTP/HTTPS status codes OR unreachable status with color-coded output for comprehensive analysis.

## User Preferences

Preferred communication style: Simple, everyday language.

## Features

- **Real subdomain discovery** using Certificate Transparency logs (crt.sh API)
- Finds actual hidden subdomains that exist, not guessed from wordlists
- Zero data usage - no API keys required
- Dual-protocol probing (HTTP and HTTPS)
- Multi-threaded scanning for speed
- Color-coded status code output
- Supports both single domain scanning and batch scanning from file
- Termux-compatible (Android terminal)
- Real-time results display

## System Architecture

### Core Technology
- **Language**: Python 3.11
- **Threading**: Multi-threaded scanning using Queue and threading modules
- **HTTP Client**: requests library for making HTTP/HTTPS requests

### Key Components

1. **SubdomainScanner Class**
   - Manages scanning operations
   - Thread pool for concurrent subdomain checks
   - Queue-based work distribution
   - Thread-safe result collection

2. **Real Subdomain Discovery**
   - Queries Certificate Transparency logs via crt.sh API
   - Extracts actual subdomains from SSL certificates
   - Discovers hidden subdomains that exist in production
   - No wordlist guessing - only real discoveries

3. **Protocol Handling**
   - Attempts HTTP first, then HTTPS if HTTP fails
   - Reports which protocol successfully responded
   - Handles connection errors gracefully

4. **Status Code Coloring**
   - 200: Green (success)
   - 301/302: Cyan (redirects)
   - 403: Yellow (forbidden)
   - 404: Red (not found)
   - 500/502/503: Magenta (server errors)
   - Other: White

### Files

- `subdomain_scanner.py`: Main scanner tool with CT log discovery
- `example.txt`: Sample domain list for batch scanning (.org domains)

## Usage

### Basic Scan
```bash
python subdomain_scanner.py -d example.com
```

### Multiple Domains
```bash
python subdomain_scanner.py -f domains.txt
```

### Adjust Threading
```bash
python subdomain_scanner.py -d example.com -t 20
```

## Configuration

### CLI Arguments
- `-d, --domain`: Target domain to scan
- `-f, --file`: File containing list of domains
- `-t, --threads`: Number of concurrent threads (default: 10)
- `--timeout`: Request timeout in seconds (default: 3)

## Dependencies

- **requests**: HTTP library for making web requests
- **colorama**: Cross-platform colored terminal output
- **urllib3**: SSL warning suppression for cleaner output
- **Standard library**: threading, queue, argparse, sys

## How It Works

The scanner discovers real subdomains by:
1. Querying Certificate Transparency logs (public SSL certificate database)
2. Extracting all subdomains that have been issued SSL certificates
3. Testing each discovered subdomain for HTTP/HTTPS accessibility
4. Reporting real status codes with color coding

This method finds actual subdomains that exist in production, including hidden ones that may not be publicly linked.

## Security Notes

- SSL verification is disabled to allow testing of self-signed certificates
- Tool is designed for authorized security research and testing only
- Shows ALL discovered subdomains (both reachable and unreachable)
- Uses public Certificate Transparency logs - no authentication required
- No data is stored or transmitted beyond the scan results

## Termux Compatibility

The tool is fully compatible with Termux on Android:
- Pure CLI interface with no GUI dependencies
- Uses standard Python libraries available in Termux
- Colored output works in Termux terminal
- Efficient threading works on mobile devices

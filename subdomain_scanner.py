#!/usr/bin/env python3
import sys
import requests
import threading
from queue import Queue
import argparse
import json
import re
import os

try:
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    class Fore:
        GREEN = RED = YELLOW = BLUE = CYAN = MAGENTA = WHITE = ''
    class Style:
        RESET_ALL = ''

try:
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
except:
    pass

# Try to import Replit Object Storage
try:
    from replit.object_storage import Client as ObjectStorageClient
    OBJECT_STORAGE_AVAILABLE = True
except ImportError:
    OBJECT_STORAGE_AVAILABLE = False

class SubdomainScanner:
    def __init__(self, domain, threads=10, timeout=3):
        self.domain = domain.strip().replace('http://', '').replace('https://', '').split('/')[0]
        self.threads = threads
        self.timeout = timeout
        self.queue = Queue()
        self.found = []
        self.lock = threading.Lock()
        
    def get_color_for_status(self, status_code):
        if status_code == 200:
            return Fore.GREEN
        elif status_code == 301 or status_code == 302:
            return Fore.CYAN
        elif status_code == 403:
            return Fore.YELLOW
        elif status_code == 404:
            return Fore.RED
        elif status_code == 503 or status_code == 502 or status_code == 500:
            return Fore.MAGENTA
        else:
            return Fore.WHITE
    
    def discover_subdomains(self):
        print(f"{Fore.YELLOW}Discovering real subdomains from Certificate Transparency logs...{Style.RESET_ALL}")
        print(f"{Fore.WHITE}Querying crt.sh database...{Style.RESET_ALL}\n")
        
        subdomains = set()
        
        try:
            url = f"https://crt.sh/?q=%.{self.domain}&output=json"
            response = requests.get(url, timeout=30)
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    
                    for entry in data:
                        name_value = entry.get('name_value', '')
                        
                        for line in name_value.split('\n'):
                            line = line.strip().lower()
                            
                            if line.endswith(self.domain):
                                line = line.replace('*.', '')
                                
                                if line and line != self.domain:
                                    subdomains.add(line)
                    
                    print(f"{Fore.GREEN}Found {len(subdomains)} unique real subdomains!{Style.RESET_ALL}\n")
                    return list(subdomains)
                    
                except json.JSONDecodeError:
                    print(f"{Fore.RED}Error parsing response from crt.sh{Style.RESET_ALL}")
                    return []
            else:
                print(f"{Fore.RED}Error: crt.sh returned status {response.status_code}{Style.RESET_ALL}")
                return []
                
        except requests.exceptions.Timeout:
            print(f"{Fore.RED}Error: Request to crt.sh timed out{Style.RESET_ALL}")
            return []
        except Exception as e:
            print(f"{Fore.RED}Error discovering subdomains: {str(e)}{Style.RESET_ALL}")
            return []
    
    def check_subdomain(self, subdomain):
        found_response = False
        
        for protocol in ['http', 'https']:
            url = f"{protocol}://{subdomain}"
            try:
                response = requests.get(url, timeout=self.timeout, allow_redirects=False, verify=False)
                status_code = response.status_code
                color = self.get_color_for_status(status_code)
                
                with self.lock:
                    result = f"{color}[{status_code}]{Style.RESET_ALL} {subdomain} ({protocol.upper()})"
                    print(result)
                    self.found.append({
                        'subdomain': subdomain,
                        'status': status_code,
                        'url': url,
                        'protocol': protocol.upper()
                    })
                found_response = True
                return
                
            except requests.exceptions.ConnectTimeout:
                continue
            except requests.exceptions.ReadTimeout:
                continue
            except requests.exceptions.ConnectionError:
                continue
            except Exception:
                continue
        
        if not found_response:
            with self.lock:
                result = f"{Fore.RED}[UNREACHABLE]{Style.RESET_ALL} {subdomain} (HTTP/HTTPS)"
                print(result)
                self.found.append({
                    'subdomain': subdomain,
                    'status': 'UNREACHABLE',
                    'url': f"http://{subdomain}",
                    'protocol': 'NONE'
                })
    
    def worker(self):
        while True:
            subdomain = self.queue.get()
            if subdomain is None:
                break
            self.check_subdomain(subdomain)
            self.queue.task_done()
    
    @staticmethod
    def load_domains_from_storage(filename):
        """Load domains from Object Storage"""
        if not OBJECT_STORAGE_AVAILABLE:
            print(f"{Fore.RED}Object Storage library not available. Install with: pip install replit-object-storage{Style.RESET_ALL}")
            return None
        
        try:
            client = ObjectStorageClient()
            print(f"{Fore.YELLOW}Loading domains from Object Storage: {filename}{Style.RESET_ALL}")
            content = client.download_as_text(filename)
            domains = [line.strip() for line in content.split('\n') if line.strip()]
            print(f"{Fore.GREEN}Loaded {len(domains)} domains from Object Storage{Style.RESET_ALL}\n")
            return domains
        except Exception as e:
            print(f"{Fore.RED}Error loading from Object Storage: {str(e)}{Style.RESET_ALL}")
            return None
    
    def scan(self):
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}Real Subdomain Discovery & Scanner{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.WHITE}Target: {self.domain}{Style.RESET_ALL}")
        print(f"{Fore.WHITE}Threads: {self.threads}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
        
        subdomains = self.discover_subdomains()
        
        if not subdomains:
            print(f"{Fore.YELLOW}No subdomains discovered. Exiting...{Style.RESET_ALL}")
            return
        
        print(f"{Fore.YELLOW}Testing {len(subdomains)} discovered subdomains...{Style.RESET_ALL}\n")
        
        threads_list = []
        for _ in range(self.threads):
            t = threading.Thread(target=self.worker)
            t.daemon = True
            t.start()
            threads_list.append(t)
        
        for subdomain in subdomains:
            self.queue.put(subdomain)
        
        self.queue.join()
        
        for _ in range(self.threads):
            self.queue.put(None)
        
        for t in threads_list:
            t.join()
        
        active_count = sum(1 for item in self.found if item['status'] != 'UNREACHABLE')
        unreachable_count = sum(1 for item in self.found if item['status'] == 'UNREACHABLE')
        
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}Scan Complete!{Style.RESET_ALL}")
        print(f"{Fore.WHITE}Active: {active_count} | Unreachable: {unreachable_count} | Total: {len(self.found)}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
        
        if self.found:
            print(f"{Fore.YELLOW}Summary:{Style.RESET_ALL}")
            for item in sorted(self.found, key=lambda x: (x['status'] if isinstance(x['status'], int) else 9999)):
                if item['status'] == 'UNREACHABLE':
                    color = Fore.RED
                else:
                    color = self.get_color_for_status(item['status'])
                print(f"  {color}[{item['status']}]{Style.RESET_ALL} {item['subdomain']} ({item['protocol']})")

def main():
    parser = argparse.ArgumentParser(
        description='Real Subdomain Discovery Tool - Finds actual subdomains using Certificate Transparency logs',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  python subdomain_scanner.py -d example.com
  python subdomain_scanner.py -d example.com -t 20
  python subdomain_scanner.py -f domains.txt
        '''
    )
    
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('-d', '--domain', help='Target domain to scan')
    group.add_argument('-f', '--file', help='File containing list of domains to scan (local file or Object Storage)')
    
    parser.add_argument('-t', '--threads', type=int, default=10,
                        help='Number of threads (default: 10)')
    parser.add_argument('--timeout', type=int, default=3,
                        help='Request timeout in seconds (default: 3)')
    parser.add_argument('--storage', action='store_true',
                        help='Load domain list from Object Storage instead of local file')
    
    args = parser.parse_args()
    
    print(f"{Fore.CYAN}")
    print(r"""
     __  ____   __  __  _  __   ____  ____  ____  ___  ___  ____   ____  ____  ____  ___  __  __
    / / / __ \ / / / / / |/ /  / __ \/ __/ / __/ / __\/ __\/ __/  / __/ /_  / / __/ / __\/ / / /
   / /_/ / /_// /_/ / /    /  / /_/ / _/  / _/  / _/  \__ \/ _/   / _/   / / / _/  / /  / /_/ / 
  /_//_/\____/\____/_/_/|_/  /_/ /_/___/ /___/ /___/ /___//___/  /_/    /_/ /___/ /_/   \____/  
    """)
    print(f"{Style.RESET_ALL}")
    
    domains = []
    if args.domain:
        domains = [args.domain]
    elif args.file:
        # Check if we should load from Object Storage
        if args.storage:
            domains = SubdomainScanner.load_domains_from_storage(args.file)
            if domains is None:
                sys.exit(1)
        else:
            # Load from local file
            try:
                with open(args.file, 'r') as f:
                    domains = [line.strip() for line in f if line.strip()]
            except FileNotFoundError:
                print(f"{Fore.RED}Error: Local domain file '{args.file}' not found!{Style.RESET_ALL}")
                print(f"{Fore.YELLOW}Tip: Use --storage flag to load from Object Storage{Style.RESET_ALL}")
                sys.exit(1)
    
    for domain in domains:
        scanner = SubdomainScanner(
            domain=domain,
            threads=args.threads,
            timeout=args.timeout
        )
        scanner.scan()
        
        if len(domains) > 1:
            print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")

if __name__ == '__main__':
    main()

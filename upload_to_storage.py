
#!/usr/bin/env python3
"""
Upload example.txt to Replit Object Storage
"""

try:
    from replit.object_storage import Client
    from colorama import Fore, Style, init
    init(autoreset=True)
except ImportError:
    print("Error: Required libraries not installed")
    print("Run: pip install replit-object-storage colorama")
    exit(1)

def upload_file_to_storage(filename):
    """Upload a file to Object Storage"""
    try:
        # Read the local file
        with open(filename, 'r') as f:
            content = f.read()
        
        # Upload to Object Storage
        client = Client()
        client.upload_from_text(filename, content)
        
        print(f"{Fore.GREEN}✓ Successfully uploaded '{filename}' to Object Storage{Style.RESET_ALL}")
        print(f"{Fore.CYAN}You can now access it with: python subdomain_scanner.py -f {filename} --storage{Style.RESET_ALL}")
        
    except FileNotFoundError:
        print(f"{Fore.RED}✗ Error: File '{filename}' not found{Style.RESET_ALL}")
    except Exception as e:
        print(f"{Fore.RED}✗ Error uploading to Object Storage: {str(e)}{Style.RESET_ALL}")

if __name__ == '__main__':
    upload_file_to_storage('example.txt')

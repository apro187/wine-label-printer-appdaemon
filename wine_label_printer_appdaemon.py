"""
Wine Label Printer - AppDaemon App
Prints wine labels from CellarTracker to Zebra printers
"""
import appdaemon.plugins.hass.hassapi as hass
import requests
import socket
import csv
import os
from io import StringIO
from datetime import datetime


class WineLabelPrinter(hass.Hass):
    
    def initialize(self):
        """Initialize the app"""
        self.log("Initializing Wine Label Printer")
        
        # Get configuration
        self.ct_username = self.args.get("cellartracker_username")
        self.ct_password = self.args.get("cellartracker_password")
        self.printer_ip = self.args.get("printer_ip", "192.168.1.100")
        self.printer_port = self.args.get("printer_port", 9100)
        self.darkness = self.args.get("printer_darkness", 15)
        
        # File path for storing printed IDs in organized directory
        self.data_dir = "/config/wine-label-printer-data"
        self.printed_ids_file = f"{self.data_dir}/printed_ids.txt"
        
        # Create data directory if it doesn't exist
        import os
        os.makedirs(self.data_dir, exist_ok=True)
        
        self.printed_ids = self.load_printed_ids()
        
        # Listen for button press (buttons emit events, not state changes)
        self.listen_event(self.print_labels_event, "call_service", 
                         domain="input_button", service="press",
                         service_data={"entity_id": "input_button.print_wine_labels"})
        
        # Also register as a service (format: "appdaemon/service_name")
        self.register_service("appdaemon/wine_label_printer_print_labels", self.print_labels_service)
        
        self.log(f"Wine Label Printer ready - printer at {self.printer_ip}:{self.printer_port}")
    
    def print_labels_service(self, namespace, domain, service, kwargs):
        """Handle service call"""
        self.print_labels()
    
    def print_labels_event(self, event_name, data, kwargs):
        """Handle button press event"""
        self.print_labels()
    
    def print_labels(self):
        """Print labels when button is pressed"""
        self.log("Print button pressed - fetching wines from CellarTracker...")
        
        try:
            # Fetch wines from CellarTracker
            wines = self.fetch_cellartracker_wines()
            
            if not wines:
                self.log("No wines to print", level="WARNING")
                self.notify_user("No wines found in CellarTracker")
                return
            
            self.log(f"Found {len(wines)} total wines in CellarTracker")
            
            # Filter out already printed wines
            new_wines = []
            for wine in wines:
                # CSV format uses 'iWine' or 'Barcode' field
                wine_id = str(wine.get('iWine', wine.get('Barcode', '')))
                if wine_id and wine_id not in self.printed_ids:
                    new_wines.append(wine)
            
            if not new_wines:
                self.log("No new wines to print - all wines already printed", level="WARNING")
                self.notify_user(f"No new wines to print ({len(wines)} already printed)")
                return
            
            self.log(f"Found {len(new_wines)} new wines to print")
            
            # Generate and send labels
            count = 0
            new_ids = []
            for wine in new_wines:
                try:
                    wine_id = str(wine.get('iWine', wine.get('Barcode', '')))
                    zpl = self.generate_zpl(wine)
                    self.send_to_printer(zpl)
                    new_ids.append(wine_id)
                    count += 1
                except Exception as e:
                    self.log(f"Error printing {wine.get('Wine', wine.get('wine', 'unknown'))}: {e}", level="ERROR")
            
            # Save newly printed IDs
            if new_ids:
                self.printed_ids.update(new_ids)
                self.save_printed_ids()
            
            self.log(f"Successfully printed {count} labels")
            self.notify_user(f"Printed {count} new wine labels")
            
        except Exception as e:
            self.log(f"Error printing labels: {e}", level="ERROR")
            self.notify_user(f"Error printing labels: {str(e)}")
    
    def fetch_cellartracker_wines(self):
        """Fetch wines from CellarTracker API"""
        url = "https://www.cellartracker.com/xlquery.asp"
        params = {
            "User": self.ct_username,
            "Password": self.ct_password,
            "Table": "Inventory",
            "Format": "csv",
            "Location": "1"  # Cellar location
        }
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        # Parse CSV response
        lines = response.text.strip().split('\n')
        if len(lines) < 2:
            return []
        
        # Parse CSV manually (simple approach)
        import csv
        from io import StringIO
        reader = csv.DictReader(StringIO(response.text))
        wines = list(reader)
        
        return wines
    
    def generate_zpl(self, wine):
        """Generate ZPL code for a wine label"""
        # Basic ZPL template for 3x1 inch label
        # CSV format uses uppercase field names: Wine, Vintage, Location
        wine_name = wine.get("Wine", wine.get("wine", "Unknown Wine"))
        vintage = wine.get("Vintage", wine.get("vintage", ""))
        location = wine.get("Location", wine.get("location", ""))
        wine_id = wine.get("iWine", wine.get("Barcode", ""))
        
        # Truncate long names
        if len(wine_name) > 30:
            wine_name = wine_name[:27] + "..."
        
        # Create QR code data with CellarTracker URL if we have an ID
        qr_data = ""
        if wine_id:
            qr_data = f"https://www.cellartracker.com/wine.asp?iWine={wine_id}"
        
        zpl = f"""^XA
^PW812
^LL203
^MD{self.darkness}
^FO10,10^A0N,30,30^FD{wine_name}^FS
^FO10,50^A0N,25,25^FDVintage: {vintage}^FS
^FO10,80^A0N,20,20^FD{location}^FS
^FO10,110^A0N,18,18^FD{datetime.now().strftime('%Y-%m-%d')}^FS"""
        
        # Add QR code on the right side if we have data
        # ^BQ = QR Code, a = model 2, N = normal orientation, 3 = magnification
        # Error correction: H = 30% (high), Q = 25%, M = 15% (default), L = 7%
        if qr_data:
            zpl += f"""
^FO650,10^BQN,2,4^FDQA,{qr_data}^FS"""
        
        zpl += """
^XZ
"""
        return zpl
    
    def send_to_printer(self, zpl):
        """Send ZPL to printer via socket"""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        
        try:
            sock.connect((self.printer_ip, self.printer_port))
            sock.sendall(zpl.encode('utf-8'))
            self.log(f"Sent label to printer")
        finally:
            sock.close()
    
    def notify_user(self, message):
        """Send notification to Home Assistant"""
        self.call_service("persistent_notification/create",
                         title="Wine Label Printer",
                         message=message)
    
    def load_printed_ids(self):
        """Load previously printed wine IDs from file"""
        try:
            with open(self.printed_ids_file, 'r') as f:
                ids = {line.strip() for line in f if line.strip()}
                self.log(f"Loaded {len(ids)} printed IDs")
                return ids
        except FileNotFoundError:
            self.log("No printed IDs file found, starting fresh")
            return set()
        except Exception as e:
            self.log(f"Error loading printed IDs: {e}", level="ERROR")
            return set()
    
    def save_printed_ids(self):
        """Save printed wine IDs to file"""
        try:
            with open(self.printed_ids_file, 'w') as f:
                for wine_id in sorted(self.printed_ids):
                    f.write(f"{wine_id}\n")
            self.log(f"Saved {len(self.printed_ids)} printed IDs")
        except Exception as e:
            self.log(f"Error saving printed IDs: {e}", level="ERROR")

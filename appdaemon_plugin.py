"""
Wine Label Printer - AppDaemon Button Wrapper
Ultra-minimal HA integration - just triggers the core app
"""
import sys
import os

# Add core/src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'core', 'src'))

import appdaemon.plugins.hass.hassapi as hass
import yaml
import logging


class WineLabelPrinter(hass.Hass):
    """Minimal wrapper - just a button to run core app"""
    
    def initialize(self):
        """Setup button listener"""
        self.log("Wine Label Printer ready")
        
        # Listen for button press
        self.listen_event(
            self.on_button_press, 
            "call_service",
            domain="input_button",
            service="press",
            service_data={"entity_id": "input_button.print_wine_labels"}
        )
        
        # Register service
        self.register_service(
            "appdaemon/wine_label_printer_print",
            self.on_service_call
        )
    
    def on_service_call(self, namespace, domain, service, kwargs):
        """Handle service call"""
        self.run_core()
    
    def on_button_press(self, event_name, data, kwargs):
        """Handle button press"""
        self.run_core()
    
    def run_core(self):
        """Run the core wine label printer app"""
        self.log("Button pressed - running core app...")
        
        try:
            # Import core app
            from wine_label_printer.main import WineLabelPrinter as CoreApp
            
            # Get paths
            core_dir = os.path.join(os.path.dirname(__file__), 'core', 'src', 'wine_label_printer')
            config_path = os.path.join(core_dir, 'config.yaml')
            
            # Load config to override printer IP
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            # Override printer IP from AppDaemon config
            printer_ip = self.args.get("printer_ip")
            if printer_ip:
                config["printer"]["ip"] = printer_ip
                self.log(f"Using printer: {printer_ip}")
            
            # Create and run core app
            app = CoreApp(config_path, config_overrides=config)
            count = app.run()
            
            # Notify user
            if count and count > 0:
                self.notify(f"✓ Printed {count} wine labels")
                self.log(f"Successfully printed {count} labels")
            else:
                self.notify("No new wines to print")
                self.log("No new wines to print")
                
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            self.log(error_msg, level="ERROR")
            self.notify(f"❌ {error_msg}")
    
    def notify(self, message):
        """Send HA notification"""
        self.call_service(
            "persistent_notification/create",
            title="Wine Label Printer",
            message=message,
            notification_id="wine_label_printer"
        )

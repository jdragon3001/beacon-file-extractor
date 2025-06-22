#!/usr/bin/env python3
"""
Simple GUI for Beacon Property File Extractor
Allows bulk URL processing with custom folder naming and output location selection.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
import sys
from pathlib import Path

# Add the src directory to the path so we can import our extractor
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from extract_venturi_urls import extract_venturi_urls_bulk

class BeaconExtractorGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Beacon Property File Extractor")
        self.root.geometry("800x600")
        
        # Variables
        self.output_directory = tk.StringVar()
        self.folder_name = tk.StringVar(value="extracted_properties")
        self.is_extracting = False
        
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the user interface"""
        
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # URL Input Section
        ttk.Label(main_frame, text="Beacon Property URLs:", font=('Arial', 10, 'bold')).grid(
            row=0, column=0, columnspan=3, sticky=tk.W, pady=(0, 5))
        
        ttk.Label(main_frame, text="Paste URLs below (one per line):").grid(
            row=1, column=0, columnspan=3, sticky=tk.W)
            
        self.url_text = scrolledtext.ScrolledText(main_frame, height=12, width=80)
        self.url_text.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(5, 10))
        
        # Folder Name Section  
        ttk.Label(main_frame, text="Folder Name:", font=('Arial', 10, 'bold')).grid(
            row=3, column=0, sticky=tk.W, pady=(10, 5))
            
        folder_entry = ttk.Entry(main_frame, textvariable=self.folder_name, width=30)
        folder_entry.grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), padx=(0, 10))
        
        # Output Directory Section
        ttk.Label(main_frame, text="Output Location:", font=('Arial', 10, 'bold')).grid(
            row=5, column=0, sticky=tk.W, pady=(10, 5))
            
        self.directory_label = ttk.Label(main_frame, text="No directory selected", 
                                       relief="sunken", anchor="w")
        self.directory_label.grid(row=6, column=0, columnspan=2, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Button(main_frame, text="Browse...", command=self.browse_directory).grid(
            row=6, column=2, sticky=tk.E)
        
        # Control Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=7, column=0, columnspan=3, pady=(20, 10))
        
        self.extract_button = ttk.Button(button_frame, text="🚀 Start Extraction", 
                                       command=self.start_extraction)
        self.extract_button.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="🧹 Clear All", command=self.clear_all).pack(side=tk.LEFT)
        
        # Progress Section
        ttk.Label(main_frame, text="Progress & Status:", font=('Arial', 10, 'bold')).grid(
            row=8, column=0, sticky=tk.W, pady=(20, 5))
            
        self.progress_text = scrolledtext.ScrolledText(main_frame, height=8, width=80, 
                                                     state='disabled')
        self.progress_text.grid(row=9, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), 
                              pady=(5, 0))
        
        # Configure grid weights for resizing
        main_frame.rowconfigure(2, weight=2)  # URL text area
        main_frame.rowconfigure(9, weight=1)  # Progress text area
        
    def browse_directory(self):
        """Open directory selection dialog"""
        directory = filedialog.askdirectory(title="Select Output Directory")
        if directory:
            self.output_directory.set(directory)
            self.directory_label.config(text=directory)
            
    def clear_all(self):
        """Clear all inputs and reset form"""
        if self.is_extracting:
            messagebox.showwarning("Warning", "Cannot clear while extraction is in progress!")
            return
            
        self.url_text.delete(1.0, tk.END)
        self.folder_name.set("extracted_properties")
        self.output_directory.set("")
        self.directory_label.config(text="No directory selected")
        self.progress_text.config(state='normal')
        self.progress_text.delete(1.0, tk.END)
        self.progress_text.config(state='disabled')
        
    def log_message(self, message):
        """Add message to progress log"""
        self.progress_text.config(state='normal')
        self.progress_text.insert(tk.END, f"{message}\n")
        self.progress_text.see(tk.END)
        self.progress_text.config(state='disabled')
        self.root.update_idletasks()
        
    def start_extraction(self):
        """Validate inputs and start extraction in separate thread"""
        if self.is_extracting:
            messagebox.showwarning("Warning", "Extraction already in progress!")
            return
            
        # Validate inputs
        urls_text = self.url_text.get(1.0, tk.END).strip()
        if not urls_text:
            messagebox.showerror("Error", "Please enter at least one URL!")
            return
            
        folder_name = self.folder_name.get().strip()
        if not folder_name:
            messagebox.showerror("Error", "Please enter a folder name!")
            return
            
        output_dir = self.output_directory.get().strip()
        if not output_dir:
            messagebox.showerror("Error", "Please select an output directory!")
            return
            
        # Parse URLs
        urls = [url.strip() for url in urls_text.split('\n') if url.strip()]
        if not urls:
            messagebox.showerror("Error", "No valid URLs found!")
            return
            
        # Create full output path
        full_output_path = os.path.join(output_dir, folder_name)
        
        # Confirm extraction
        result = messagebox.askyesno("Confirm Extraction", 
                                   f"Extract {len(urls)} properties to:\n{full_output_path}\n\nProceed?")
        if not result:
            return
            
        # Start extraction in separate thread
        self.is_extracting = True
        self.extract_button.config(text="⏳ Extracting...", state='disabled')
        
        # Clear previous progress
        self.progress_text.config(state='normal')
        self.progress_text.delete(1.0, tk.END)
        self.progress_text.config(state='disabled')
        
        # Start extraction thread
        extraction_thread = threading.Thread(target=self.run_extraction, 
                                            args=(urls, full_output_path))
        extraction_thread.daemon = True
        extraction_thread.start()
        
    def run_extraction(self, urls, output_path):
        """Run the extraction process in a separate thread"""
        try:
            self.log_message(f"🚀 Starting extraction of {len(urls)} properties...")
            self.log_message(f"📁 Output directory: {output_path}")
            self.log_message(f"📊 Processing {len(urls)} URLs:")
            for i, url in enumerate(urls, 1):
                self.log_message(f"   {i}. {url}")
            self.log_message("=" * 60)
            
            # Run the extraction normally (let console output go to console)
            success_count, total_count = extract_venturi_urls_bulk(urls, output_path)
            
            self.log_message("=" * 60)
            self.log_message(f"🎉 EXTRACTION COMPLETE!")
            self.log_message(f"✅ Successfully processed: {success_count}/{total_count}")
            self.log_message(f"❌ Failed: {total_count - success_count}")
            self.log_message(f"📂 Files saved to: {output_path}")
            self.log_message(f"📄 Consolidated CSV: {output_path}/property_summaries.csv")
            
            # Show completion message
            self.root.after(0, lambda: messagebox.showinfo("Complete", 
                f"Extraction completed!\n\nSuccessful: {success_count}/{total_count}\nLocation: {output_path}"))
            
        except Exception as e:
            error_msg = f"❌ Extraction failed: {str(e)}"
            self.log_message(error_msg)
            self.root.after(0, lambda: messagebox.showerror("Error", error_msg))
            
        finally:
            # Re-enable button
            self.is_extracting = False
            self.root.after(0, lambda: self.extract_button.config(text="🚀 Start Extraction", state='normal'))

def main():
    """Main function to run the GUI"""
    root = tk.Tk()
    app = BeaconExtractorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main() 
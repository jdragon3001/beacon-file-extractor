#!/usr/bin/env python3
"""
Bulk Extract and download documents from Venturi blob URLs
Processes multiple properties and creates separate folders for each
Now includes CSV summary extraction functionality
"""

import time
import re
import base64
import csv
from pathlib import Path
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import requests
import html
from typing import List, Dict, Optional

def extract_property_summary(page_source: str, url: str) -> Dict[str, str]:
    """Extract property summary information from the page"""
    
    summary = {
        'url': url,
        'parcel_number': '',
        'alt_parcel_number': '',
        'property_address': '',
        'property_class': '',
        'class_code': '',
        'nbhd_code': '',
        'neighborhood': '',
        'legal_description': '',
        'township': '',
        'creation': '',
        'taxing_district': ''
    }
    
    try:
        # Common patterns for extracting summary data from table structures
        summary_patterns = {
            'parcel_number': [
                r'<strong>Parcel Number</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Parcel Number[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>',
                r'Parcel[^:]*:\s*([0-9\-\.]+)'
            ],
            'alt_parcel_number': [
                r'<strong>Alt Parcel Number</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Alt Parcel Number[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ],
            'property_address': [
                r'<strong>Property Address</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+?(?:<br>[^<]+)?)</span>',
                r'Property Address[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+?(?:<br>[^<]+)?)</span>'
            ],
            'property_class': [
                r'<strong>Property Class</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Property Class[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ],
            'class_code': [
                r'<strong>Class Code</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Class Code[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ],
            'nbhd_code': [
                r'<strong>Nbhd Code</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Nbhd Code[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ],
            'neighborhood': [
                r'<strong>Neighborhood</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Neighborhood[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ],
            'legal_description': [
                r'<strong>Legal Description</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Legal Description[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ],
            'township': [
                r'<strong>Township</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Township[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ],
            'creation': [
                r'<strong>Creation</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Creation[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ],
            'taxing_district': [
                r'<strong>Taxing District</strong>[^<]*</th>\s*<td[^>]*>.*?<span>([^<]+)</span>',
                r'Taxing District[^<]*</th>\s*<td[^>]*>[^<]*<[^>]*>\s*<span>([^<]+)</span>'
            ]
        }
        
        # Extract each field using the patterns
        for field, patterns in summary_patterns.items():
            for pattern in patterns:
                matches = re.findall(pattern, page_source, re.IGNORECASE | re.DOTALL)
                if matches:
                    value = matches[0].strip()
                    # Clean the value
                    value = re.sub(r'<br\s*/?>', ' ', value)  # Convert <br> to space
                    value = re.sub(r'<[^>]+>', '', value)  # Remove any HTML tags
                    value = html.unescape(value)  # Decode HTML entities
                    value = re.sub(r'\s+', ' ', value)  # Normalize whitespace
                    value = value.replace('"', '').replace("'", "")  # Remove quotes
                    
                    # Length check to prevent overly long values (especially for property_address)
                    if field == 'property_address' and len(value) > 100:
                        continue  # Skip this match, try next pattern
                    
                    # Check for JSON-like content that indicates we grabbed too much
                    if any(char in value for char in ['{', '}', '[', ']', 'LayerId', 'true', 'false']):
                        continue  # Skip this match, try next pattern
                    
                    if value and value.lower() not in ['', 'n/a', 'none', '&nbsp;'] and len(value) < 200:
                        summary[field] = value
                        break
        
        # Extract from KeyValue in URL as backup for parcel number
        if not summary['parcel_number'] or summary['parcel_number'] == '0':
            property_match = re.search(r'KeyValue=([^&]+)', url)
            if property_match:
                summary['parcel_number'] = property_match.group(1)
                print(f"   📍 Extracted parcel from URL: {summary['parcel_number']}")
        
        print(f"📊 Extracted summary data:")
        for key, value in summary.items():
            if value and key != 'url':
                print(f"   {key}: {value}")
        
    except Exception as e:
        print(f"⚠️  Error extracting summary: {e}")
    
    return summary

def extract_property_address(page_source: str, url: str) -> str:
    """Extract property address from page content to use as folder name"""
    
    # First try to extract from summary data
    summary = extract_property_summary(page_source, url)
    if summary['property_address'] and len(summary['property_address']) < 100:
        address = summary['property_address']
        # Clean address for folder name
        clean_address = re.sub(r'[<>:"/\\|?*]', '', address)
        clean_address = re.sub(r'\s+', '_', clean_address.strip())
        clean_address = clean_address.replace(',', '')
        
        # Include parcel number for uniqueness
        parcel = summary['parcel_number'] or 'unknown'
        folder_name = f"{clean_address}_{parcel}".replace('__', '_')
        
        # Final length check for Windows path limits
        if len(folder_name) < 100:
            print(f"📍 Using address from summary: {folder_name}")
            return folder_name
        else:
            print(f"⚠️  Address too long, falling back to parcel ID")
    
    # If summary address failed or was too long, use parcel number
    if summary['parcel_number']:
        folder_name = f"Property_{summary['parcel_number']}"
        print(f"📍 Using parcel number: {folder_name}")
        return folder_name
    
    # Fallback to original method
    try:
        property_match = re.search(r'KeyValue=([^&]+)', url)
        if property_match:
            property_id = property_match.group(1)
            
            # Try to extract a readable address first
            try:
                # More specific patterns for property address extraction
                address_patterns = [
                    # Look for Property Address in table rows
                    r'<td[^>]*>Property Address[^<]*</td>\s*<td[^>]*>([^<]+)</td>',
                    r'Property Address[^<]*<[^>]*>([^<]+)<',
                    # Look for street addresses in table cells
                    r'<td[^>]*>\s*(\d+\s+[A-Za-z][^<]*(?:ST|AVE|RD|LN|DR|CT|WAY|PL|BLVD|CIR)[^<]*)\s*</td>',
                    # Look for parcel description
                    r'Parcel[^>]*</td>\s*<td[^>]*>([^<]*\d+[^<]*[A-Za-z][^<]*)</td>'
                ]
                
                for pattern in address_patterns:
                    matches = re.findall(pattern, page_source, re.IGNORECASE | re.DOTALL)
                    for address in matches:
                        address = address.strip()
                        # Filter out unwanted matches
                        if (len(address) > 8 and 
                            not address.lower().startswith(('report', 'monroe county', 'beacon')) and
                            not address.lower().endswith(('pdf', 'html')) and
                            any(char.isdigit() for char in address) and
                            'kirkwood' not in address.lower()):  # Avoid generic addresses
                            
                            # Clean address for folder name
                            clean_address = re.sub(r'[<>:"/\\|?*]', '', address)
                            clean_address = re.sub(r'\s+', '_', clean_address.strip())
                            clean_address = clean_address.replace(',', '')
                            print(f"📍 Using address: {clean_address} (ID: {property_id})")
                            return f"{clean_address}_{property_id}"
            except Exception as e:
                print(f"⚠️  Address extraction failed: {e}")
            
            # Fallback to just property ID
            print(f"🔧 Using property ID as folder name: {property_id}")
            return f"Property_{property_id}"
    except:
        pass
    
    # Final fallback
    timestamp = int(time.time())
    print(f"🔧 Using timestamp as folder name: {timestamp}")
    return f"Property_{timestamp}"

def extract_venturi_urls_single(url: str, base_output_dir: Path) -> tuple[bool, Dict[str, str]]:
    """Extract documents from a single property URL and return success status and summary"""
    
    # Setup browser
    options = uc.ChromeOptions()
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--disable-web-security")
    options.add_argument("--allow-running-insecure-content")
    
    driver = uc.Chrome(options=options)
    
    try:
        print(f"\n{'='*80}")
        print(f"🌐 Processing: {url}")
        print(f"{'='*80}")
        
        driver.get(url)
        time.sleep(5)
        
        # Handle T&C if present - try multiple approaches
        tc_handled = False
        tc_attempts = 0
        while not tc_handled and tc_attempts < 3:
            try:
                # Try different button texts and selectors
                agree_selectors = [
                    "//button[contains(text(), 'Agree')]",
                    "//button[contains(text(), 'AGREE')]", 
                    "//input[@value='Agree']",
                    "//button[contains(@class, 'agree')]",
                    "//a[contains(text(), 'Agree')]"
                ]
                
                for selector in agree_selectors:
                    try:
                        agree_button = driver.find_element(By.XPATH, selector)
                        if agree_button.is_displayed():
                            print(f"✅ Found T&C - clicking Agree... (attempt {tc_attempts + 1})")
                            agree_button.click()
                            time.sleep(3)
                            tc_handled = True
                            break
                    except:
                        continue
                
                if not tc_handled:
                    tc_attempts += 1
                    if tc_attempts < 3:
                        print(f"⏳ Waiting for T&C to appear... (attempt {tc_attempts})")
                        time.sleep(5)
                    else:
                        print("ℹ️  No T&C found after multiple attempts")
                        tc_handled = True
                        
            except Exception as e:
                print(f"⚠️  T&C handling error: {e}")
                tc_handled = True
        
        print(f"📋 Page ready: {driver.title}")
        
        # Get page source to extract property info
        page_source = driver.page_source
        
        # Extract property summary first
        summary = extract_property_summary(page_source, url)
        
        # Extract property address for folder name
        property_address = extract_property_address(page_source, url)
        print(f"📍 Property folder: {property_address}")
        
        # Create property-specific output directory
        property_dir = base_output_dir / property_address
        property_dir.mkdir(exist_ok=True, parents=True)
        
        # Create photos subfolder
        photos_dir = property_dir / "photos"
        photos_dir.mkdir(exist_ok=True)
        
        print(f"\n🔍 Extracting Venturi blob URLs...")
        
        # Find all Venturi PDF URLs and categorize them
        all_venturi_pdf_matches = re.findall(r'https://venturi\.blob\.core\.windows\.net/fd-\d+/[^\s\'"]+\.pdf[^\s\'"]*', page_source)
        
        form11_pdfs = []
        prc_pdfs = []
        plat_pdfs = []
        
        for url_match in all_venturi_pdf_matches:
            clean_url = html.unescape(url_match)
            
            # Try to find the context around this URL to get the title
            url_context_pattern = rf'([^<>]*(?:value="[^"]*"|>[^<]*<)[^<>]*){re.escape(url_match)}([^<>]*)'
            context_match = re.search(url_context_pattern, page_source)
            
            if context_match:
                context = context_match.group(1) + context_match.group(2)
                # Extract title from context
                title_match = re.search(r'value="([^"]*)"', context)
                title = title_match.group(1) if title_match else "PDF Document"
            else:
                title = "PDF Document"
            
            # Categorize PDFs based on title and content
            title_lower = title.lower()
            url_lower = clean_url.lower()
            
            if ('form 11' in title_lower or 
                'notice' in title_lower or 
                'assessment' in title_lower or 
                'land_and_structures' in title_lower):
                form11_pdfs.append((clean_url, title))
                print(f"📄 Found Form 11: {title}")
                
            elif ('property record card' in title_lower or 
                  'prc' in title_lower or 
                  '2025' in title or
                  'property_overview' in title_lower):
                prc_pdfs.append((clean_url, title))
                print(f"📄 Found PRC: {title}")
                  
            elif ('c150' in title_lower or 
                  'plat' in title_lower or 
                  'plat' in url_lower):
                plat_pdfs.append((clean_url, title))
                print(f"🚫 Skipping Plat PDF: {title}")
                
            else:
                print(f"❓ Unknown PDF type: {title}")
        
        # Find sketch images vs property photos
        sketch_images = []
        property_photos = []
        
        # Split page into sections to better identify sketches vs photos
        page_sections = page_source.split('<div')
        
        for section in page_sections:
            if 'sketch' in section.lower():
                # This section likely contains sketches
                sketch_matches = re.findall(r'src="(https://venturi\.blob\.core\.windows\.net/[^"]+)"', section)
                for url_match in sketch_matches:
                    clean_url = html.unescape(url_match)
                    if clean_url not in [img[0] for img in sketch_images]:
                        sketch_images.append((clean_url, "sketch"))
                        print(f"🖼️  Found sketch: {clean_url[:60]}...")
                        
            elif 'photo' in section.lower():
                # This section likely contains property photos
                photo_matches = re.findall(r'src="(https://venturi\.blob\.core\.windows\.net/[^"]+)"', section)
                for url_match in photo_matches:
                    clean_url = html.unescape(url_match)
                    if clean_url not in [img[0] for img in property_photos]:
                        property_photos.append((clean_url, "photo"))
                        print(f"📸 Found property photo: {clean_url[:60]}...")
        
        # If we didn't find sketches in dedicated sections, look more broadly
        if not sketch_images:
            print("🔍 No sketches found in dedicated sections, searching more broadly...")
            all_image_matches = re.findall(r'src="(https://venturi\.blob\.core\.windows\.net/[^"]+)"', page_source)
            
            for url_match in all_image_matches:
                clean_url = html.unescape(url_match)
                url_lower = clean_url.lower()
                
                # Try to identify sketches by URL patterns or context
                if any(pattern in url_lower for pattern in ['sketch', 'drawing', 'plan', 'blueprint']):
                    sketch_images.append((clean_url, "sketch"))
                    print(f"🖼️  Found sketch: {clean_url[:60]}...")
                else:
                    # Assume it's a property photo
                    property_photos.append((clean_url, "photo"))
                    print(f"📸 Found property photo: {clean_url[:60]}...")
        
        print(f"\n📊 SUMMARY for {property_address}:")
        print(f"   Form 11 PDFs: {len(form11_pdfs)}")
        print(f"   PRC PDFs: {len(prc_pdfs)}")
        print(f"   Plat PDFs: {len(plat_pdfs)} (will skip)")
        print(f"   Sketch images: {len(sketch_images)}")
        print(f"   Property photos: {len(property_photos)}")
        
        downloads = 0
        
        # Download Form 11 PDFs
        for i, (url_match, title) in enumerate(form11_pdfs):
            try:
                print(f"\n📄 Downloading Form 11 {i+1}/{len(form11_pdfs)}: {title}")
                
                filename = "Notice_of_Assessment_of_Land_and_Structures.pdf"
                
                response = requests.get(url_match, timeout=60)
                if response.status_code == 200:
                    file_path = property_dir / filename
                    with open(file_path, 'wb') as f:
                        f.write(response.content)
                    
                    print(f"✅ Downloaded: {filename} ({len(response.content)} bytes)")
                    downloads += 1
                else:
                    print(f"❌ Download failed: HTTP {response.status_code}")
                
                time.sleep(1)
                
            except Exception as e:
                print(f"❌ Error downloading Form 11: {e}")
                continue
        
        # Download PRC PDFs
        for i, (url_match, title) in enumerate(prc_pdfs):
            try:
                print(f"\n📄 Downloading PRC {i+1}/{len(prc_pdfs)}: {title}")
                
                filename = "Property_Overview.pdf"
                
                response = requests.get(url_match, timeout=60)
                if response.status_code == 200:
                    file_path = property_dir / filename
                    with open(file_path, 'wb') as f:
                        f.write(response.content)
                    
                    print(f"✅ Downloaded: {filename} ({len(response.content)} bytes)")
                    downloads += 1
                else:
                    print(f"❌ Download failed: HTTP {response.status_code}")
                
                time.sleep(1)
                
            except Exception as e:
                print(f"❌ Error downloading PRC: {e}")
                continue
        
        # Download sketch images
        for i, (url_match, img_type) in enumerate(sketch_images):
            try:
                print(f"\n🖼️  Downloading sketch {i+1}/{len(sketch_images)}...")
                
                # Determine file extension from URL
                if '.png' in url_match.lower():
                    ext = 'png'
                elif '.jpg' in url_match.lower() or '.jpeg' in url_match.lower():
                    ext = 'jpg'
                else:
                    ext = 'png'  # Default
                
                filename = f"sketch{i+1}.{ext}"
                
                response = requests.get(url_match, timeout=60)
                if response.status_code == 200:
                    file_path = property_dir / filename
                    with open(file_path, 'wb') as f:
                        f.write(response.content)
                    
                    print(f"✅ Downloaded: {filename} ({len(response.content)} bytes)")
                    downloads += 1
                else:
                    print(f"❌ Download failed: HTTP {response.status_code}")
                
                time.sleep(1)
                
            except Exception as e:
                print(f"❌ Error downloading sketch: {e}")
                continue
        
        # Download property photos to photos subfolder
        for i, (url_match, img_type) in enumerate(property_photos):
            try:
                print(f"\n📸 Downloading property photo {i+1}/{len(property_photos)}...")
                
                # Determine file extension from URL
                if '.png' in url_match.lower():
                    ext = 'png'
                elif '.jpg' in url_match.lower() or '.jpeg' in url_match.lower():
                    ext = 'jpg'
                else:
                    ext = 'jpg'  # Default for photos
                
                filename = f"photo{i+1}.{ext}"
                
                response = requests.get(url_match, timeout=60)
                if response.status_code == 200:
                    file_path = photos_dir / filename
                    with open(file_path, 'wb') as f:
                        f.write(response.content)
                    
                    print(f"✅ Downloaded: {filename} ({len(response.content)} bytes)")
                    downloads += 1
                else:
                    print(f"❌ Download failed: HTTP {response.status_code}")
                
                time.sleep(1)
                
            except Exception as e:
                print(f"❌ Error downloading property photo: {e}")
                continue
        
        # Save individual property summary to CSV in the property folder
        save_to_csv([summary], property_dir)
        
        print(f"\n🎯 PROPERTY SUMMARY: {downloads} files downloaded for {property_address}")
        print(f"📁 Files saved to: {property_dir}")
        print(f"📁 Photos saved to: {photos_dir}")
        print(f"📄 Property summary saved to: {property_dir}/property_summaries.csv")
        
        return True, summary
        
    except Exception as e:
        print(f"❌ Major error processing {url}: {e}")
        # Return empty summary on error
        return False, {'url': url, 'parcel_number': '', 'alt_parcel_number': '', 'property_address': '', 
                      'property_class': '', 'class_code': '', 'nbhd_code': '', 'neighborhood': '',
                      'legal_description': '', 'township': '', 'creation': '', 'taxing_district': ''}
        
    finally:
        print("🔚 Closing browser...")
        try:
            driver.quit()
        except Exception as e:
            # Ignore Chrome cleanup errors
            pass

def extract_venturi_urls_bulk(urls: List[str], output_dir: str = "output/bulk_extracted"):
    """Process multiple property URLs and save summaries to CSV"""
    
    base_output_dir = Path(output_dir)
    base_output_dir.mkdir(exist_ok=True, parents=True)
    
    successful = 0
    failed = 0
    summaries = []
    
    print(f"\n🚀 BULK PROCESSING: {len(urls)} properties")
    print(f"📁 Output directory: {base_output_dir}")
    
    for i, url in enumerate(urls, 1):
        print(f"\n🏠 Processing property {i}/{len(urls)}")
        
        try:
            success, summary = extract_venturi_urls_single(url.strip(), base_output_dir)
            summaries.append(summary)  # Always add summary, even if processing failed
            
            if success:
                successful += 1
                print(f"✅ Property {i} completed successfully")
            else:
                failed += 1
                print(f"❌ Property {i} failed")
                
        except Exception as e:
            failed += 1
            print(f"❌ Property {i} failed with error: {e}")
            # Add empty summary for failed property
            summaries.append({'url': url.strip(), 'parcel_number': '', 'alt_parcel_number': '', 
                            'property_address': '', 'property_class': '', 'class_code': '', 
                            'nbhd_code': '', 'neighborhood': '', 'legal_description': '', 
                            'township': '', 'creation': '', 'taxing_district': ''})
        
        # Brief pause between properties
        if i < len(urls):
            print("⏳ Pausing before next property...")
            time.sleep(3)
    
    # Save consolidated summaries to CSV in the main output directory
    print(f"\n📊 Saving consolidated property summaries to CSV...")
    save_to_csv(summaries, base_output_dir)
    
    print(f"\n🎉 BULK PROCESSING COMPLETE!")
    print(f"✅ Successful: {successful}")
    print(f"❌ Failed: {failed}")
    print(f"📁 All files saved to: {base_output_dir}")
    print(f"📄 Consolidated summary saved to: {base_output_dir}/property_summaries.csv")
    print(f"📄 Individual summaries saved in each property folder")
    
    return successful, len(urls)

def extract_venturi_urls():
    """Single property extraction (for backward compatibility)"""
    url = "https://beacon.schneidercorp.com/Application.aspx?AppID=1171&LayerID=31894&PageTypeID=4&PageID=12999&Q=0000000000&KeyValue=53-00-00-000-000.000-000"
    base_output_dir = Path("output/venturi_extracted")
    base_output_dir.mkdir(exist_ok=True, parents=True)
    
    success, summary = extract_venturi_urls_single(url, base_output_dir)
    
    # CSV is already saved in the property folder by extract_venturi_urls_single
    
    return success

def save_to_csv(summaries: List[Dict[str, str]], output_dir: Path):
    """Save property summaries to a CSV file"""
    
    if not summaries:
        print("⚠️  No summaries to save to CSV")
        return
    
    csv_file = output_dir / "property_summaries.csv"
    
    try:
        fieldnames = [
            'parcel_number', 'alt_parcel_number', 'property_address', 
            'property_class', 'class_code', 'nbhd_code', 'neighborhood',
            'legal_description', 'township', 'creation', 'taxing_district', 'url'
        ]
        
        with open(csv_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for summary in summaries:
                writer.writerow(summary)
        
        print(f"✅ Saved {len(summaries)} property summaries to: {csv_file}")
        
    except Exception as e:
        print(f"❌ Error saving CSV: {e}")

if __name__ == "__main__":
    # Example usage - you can modify this to test with multiple URLs
    test_urls = [
        "https://beacon.schneidercorp.com/Application.aspx?AppID=1171&LayerID=31894&PageTypeID=4&PageID=12999&Q=0000000000&KeyValue=53-00-00-000-000.000-000"
        # Add more URLs here for testing
    ]
    
    if len(test_urls) == 1:
        # Single property
        extract_venturi_urls()
    else:
        # Multiple properties
        extract_venturi_urls_bulk(test_urls) 
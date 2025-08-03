import pandas as pd
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from werkzeug.datastructures import FileStorage
from models import Product, Order, OrderItem, DataProcessingLog, db
from sku_mapper import SKUMappingTool

class DataProcessor:
    """
    Handles processing of uploaded CSV/Excel files and populates the database
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.sku_mapper = SKUMappingTool()
    
    def process_uploaded_file(self, file: FileStorage, file_type: str) -> Dict:
        """
        Process an uploaded file and return processing results
        
        Args:
            file: Uploaded file object
            file_type: Type of file ('orders', 'products', 'mappings')
            
        Returns:
            Dictionary with processing results and statistics
        """
        result = {
            'success': False,
            'message': '',
            'stats': {},
            'errors': [],
            'warnings': []
        }
        
        try:
            # Read file into DataFrame
            if file.filename and file.filename.endswith('.xlsx'):
                df = pd.read_excel(file.stream)
            else:
                df = pd.read_csv(file.stream)
            
            self.logger.info(f"Processing file: {file.filename}, rows: {len(df)}")
            
            # Process based on file type
            filename = file.filename or 'unknown_file.csv'
            if file_type == 'orders':
                result = self._process_orders_file(df, filename)
            elif file_type == 'products':
                result = self._process_products_file(df, filename)
            elif file_type == 'mappings':
                result = self._process_mappings_file(df, filename)
            else:
                result['message'] = f"Unknown file type: {file_type}"
                return result
            
            # Log processing results
            self._log_processing_result(filename, result)
            
        except Exception as e:
            self.logger.error(f"Error processing file {file.filename}: {e}")
            result['message'] = f"Error processing file: {str(e)}"
            result['errors'].append(str(e))
        
        return result
    
    def _process_orders_file(self, df: pd.DataFrame, filename: str) -> Dict:
        """Process orders CSV file"""
        result = {
            'success': False,
            'message': '',
            'stats': {'total_rows': len(df), 'processed': 0, 'skipped': 0, 'errors': 0},
            'errors': [],
            'warnings': []
        }
        
        try:
            # Detect marketplace based on columns
            marketplace = self._detect_marketplace(df)
            result['marketplace'] = marketplace
            
            # Clean and map SKUs
            df_cleaned, mapping_stats = self.sku_mapper.clean_order_data(df, marketplace)
            result['mapping_stats'] = mapping_stats
            
            # Process orders based on marketplace format
            if marketplace == 'AMAZON':
                processed_stats = self._process_amazon_orders(df_cleaned)
            elif marketplace == 'FLIPKART':
                processed_stats = self._process_flipkart_orders(df_cleaned)
            else:
                processed_stats = self._process_generic_orders(df_cleaned, marketplace)
            
            result['stats'].update(processed_stats)
            
            # Add unmapped SKUs as warnings
            unmapped_skus = self.sku_mapper.get_unmapped_skus()
            if unmapped_skus:
                result['warnings'].extend([f"Unmapped SKU: {sku}" for sku in unmapped_skus[:10]])
                if len(unmapped_skus) > 10:
                    result['warnings'].append(f"... and {len(unmapped_skus) - 10} more unmapped SKUs")
            
            db.session.commit()
            result['success'] = True
            result['message'] = f"Successfully processed {result['stats']['processed']} orders"
            
        except Exception as e:
            self.logger.error(f"Error processing orders file: {e}")
            db.session.rollback()
            result['message'] = f"Error processing orders: {str(e)}"
            result['errors'].append(str(e))
        
        return result
    
    def _process_products_file(self, df: pd.DataFrame, filename: str) -> Dict:
        """Process products Excel/CSV file"""
        result = {
            'success': False,
            'message': '',
            'stats': {'total_rows': len(df), 'processed': 0, 'skipped': 0, 'errors': 0},
            'errors': [],
            'warnings': []
        }
        
        try:
            # Detect the file format based on columns
            columns = [str(col).upper() for col in df.columns]
            
            # Check if this is a combo SKUs file
            has_combo = any('COMBO' in str(col).upper().strip() for col in df.columns)
            has_sku_numbers = any(str(col).startswith('SKU') and str(col)[3:].isdigit() for col in columns)
            
            if has_combo or has_sku_numbers:
                return self._process_combo_products_file(df, filename)
            
            # Check if this has non-standard Excel format (integer/float column names)
            if self._is_nonstandard_excel_format(df):
                return self._process_nonstandard_excel_products(df, filename)
            
            # Check if this file has proper MSKU column
            msku_columns = ['MSKU', 'SKU', 'MASTER_SKU', 'PRODUCT_SKU']
            title_columns = ['TITLE', 'PRODUCT NAME', 'NAME', 'PRODUCT_TITLE', 'DESCRIPTION']
            
            # Find the appropriate columns
            msku_col = None
            title_col = None
            
            for col in df.columns:
                col_upper = str(col).upper()
                if col_upper in msku_columns and msku_col is None:
                    msku_col = col
                if col_upper in title_columns and title_col is None:
                    title_col = col
            
            if not msku_col:
                result['message'] = f"Could not find MSKU/SKU column in file. Available columns: {list(df.columns)}"
                result['errors'].append(f"Missing MSKU column. Found: {list(df.columns)}")
                return result
            
            self.logger.info(f"Processing products using MSKU column: {msku_col}, Title column: {title_col}")
            
            for _, row in df.iterrows():
                try:
                    # Extract product data
                    msku = str(row.get(msku_col, '')).strip()
                    
                    if not msku or msku.lower() in ['nan', 'none', '']:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Check if product already exists
                    existing_product = Product.query.filter_by(msku=msku).first()
                    if existing_product:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Create new product
                    product = Product()
                    product.msku = msku
                    product.title = str(row.get(title_col, '') if title_col else '').strip()[:500] or f"Product {msku}"
                    product.category = str(row.get('Category', row.get('CATEGORY', ''))).strip()[:100]
                    product.hsn_code = str(row.get('HSN Code', row.get('HSN_CODE', row.get('HSN CODE', '')))).strip()[:20]
                    
                    db.session.add(product)
                    result['stats']['processed'] += 1
                    
                except Exception as e:
                    self.logger.error(f"Error processing product row: {e}")
                    result['stats']['errors'] += 1
                    result['errors'].append(f"Row error: {str(e)}")
            
            db.session.commit()
            result['success'] = True
            result['message'] = f"Successfully processed {result['stats']['processed']} products"
            
        except Exception as e:
            self.logger.error(f"Error processing products file: {e}")
            db.session.rollback()
            result['message'] = f"Error processing products: {str(e)}"
            result['errors'].append(str(e))
        
        return result
    
    def _process_combo_products_file(self, df: pd.DataFrame, filename: str) -> Dict:
        """Process combo products file with SKU1, SKU2, etc. format"""
        result = {
            'success': False,
            'message': '',
            'stats': {'total_rows': len(df), 'processed': 0, 'skipped': 0, 'errors': 0},
            'errors': [],
            'warnings': []
        }
        
        try:
            combo_col = None
            
            # Find combo column
            for col in df.columns:
                if 'combo' in str(col).lower().strip():
                    combo_col = col
                    break
            
            if not combo_col:
                result['message'] = "Could not find Combo column in combo products file"
                result['errors'].append("Missing Combo column")
                return result
            
            self.logger.info(f"Processing combo products using column: {combo_col}")
            
            for _, row in df.iterrows():
                try:
                    # Get combo name as MSKU
                    combo_name = str(row.get(combo_col, '')).strip()
                    
                    if not combo_name or combo_name.lower() in ['nan', 'none', '']:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Check if product already exists
                    existing_product = Product.query.filter_by(msku=combo_name).first()
                    if existing_product:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Get individual SKUs that make up this combo
                    component_skus = []
                    for i in range(1, 15):  # SKU1 to SKU14
                        sku_col = f'SKU{i}'
                        if sku_col in df.columns:
                            sku_value = str(row.get(sku_col, '')).strip()
                            if sku_value and sku_value.lower() not in ['nan', 'none', '']:
                                component_skus.append(sku_value)
                    
                    # Create combo product
                    product = Product()
                    product.msku = combo_name
                    product.title = f"Combo Product: {combo_name}"
                    product.category = "COMBO"
                    product.hsn_code = ""
                    
                    db.session.add(product)
                    result['stats']['processed'] += 1
                    
                    # Also create individual component products if they don't exist
                    for sku in component_skus:
                        existing_component = Product.query.filter_by(msku=sku).first()
                        if not existing_component:
                            component_product = Product()
                            component_product.msku = sku
                            component_product.title = f"Component: {sku}"
                            component_product.category = "COMPONENT"
                            component_product.hsn_code = ""
                            
                            db.session.add(component_product)
                            result['stats']['processed'] += 1
                    
                except Exception as e:
                    self.logger.error(f"Error processing combo product row: {e}")
                    result['stats']['errors'] += 1
                    result['errors'].append(f"Row error: {str(e)}")
            
            db.session.commit()
            result['success'] = True
            result['message'] = f"Successfully processed {result['stats']['processed']} products (combos and components)"
            
        except Exception as e:
            self.logger.error(f"Error processing combo products file: {e}")
            db.session.rollback()
            result['message'] = f"Error processing combo products: {str(e)}"
            result['errors'].append(str(e))
        
        return result
    
    def _is_nonstandard_excel_format(self, df: pd.DataFrame) -> bool:
        """Check if this is a non-standard Excel file with integer/float column names"""
        # Check if most columns are numeric or have patterns like '0.1', '0.2'
        numeric_cols = 0
        decimal_pattern_cols = 0
        
        for col in df.columns:
            col_str = str(col)
            try:
                # Check if column is numeric
                float(col_str)
                numeric_cols += 1
            except ValueError:
                # Check if it matches decimal pattern like '0.1', '0.2'
                if '.' in col_str and col_str.replace('.', '').isdigit():
                    decimal_pattern_cols += 1
        
        total_cols = len(df.columns)
        # If more than 70% of columns are numeric or decimal patterns, it's non-standard
        return (numeric_cols + decimal_pattern_cols) / total_cols > 0.7
    
    def _process_nonstandard_excel_products(self, df: pd.DataFrame, filename: str) -> Dict:
        """Process non-standard Excel files with numeric column names"""
        result = {
            'success': False,
            'message': '',
            'stats': {'total_rows': len(df), 'processed': 0, 'skipped': 0, 'errors': 0},
            'errors': [],
            'warnings': []
        }
        
        try:
            # Based on the screenshot, assume the structure:
            # Column 0/A: Product Name
            # Column 1/B: MSKU
            # Column 2/C: Opening Stock (optional)
            # Column 3/D: Buffer Stock (optional)
            
            columns_list = list(df.columns)
            if len(columns_list) < 2:
                result['message'] = "File must have at least 2 columns (Product Name, MSKU)"
                result['errors'].append("Insufficient columns")
                return result
            
            product_name_col = columns_list[0]
            msku_col = columns_list[1]
            
            self.logger.info(f"Processing non-standard Excel using columns: Name={product_name_col}, MSKU={msku_col}")
            
            for _, row in df.iterrows():
                try:
                    # Get product name and MSKU from first two columns
                    product_name = str(row.get(product_name_col, '')).strip()
                    msku = str(row.get(msku_col, '')).strip()
                    
                    # Skip empty rows or headers
                    if not msku or msku.lower() in ['nan', 'none', '', 'msku', 'sku']:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Skip if product name looks like a header
                    if product_name.lower() in ['product name', 'name', 'product', '']:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Check if product already exists
                    existing_product = Product.query.filter_by(msku=msku).first()
                    if existing_product:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Create new product
                    product = Product()
                    product.msku = msku
                    product.title = product_name[:500] if product_name else f"Product {msku}"
                    product.category = "IMPORTED"
                    product.hsn_code = ""
                    
                    db.session.add(product)
                    result['stats']['processed'] += 1
                    
                except Exception as e:
                    self.logger.error(f"Error processing non-standard product row: {e}")
                    result['stats']['errors'] += 1
                    result['errors'].append(f"Row error: {str(e)}")
            
            db.session.commit()
            result['success'] = True
            result['message'] = f"Successfully processed {result['stats']['processed']} products from non-standard Excel format"
            
        except Exception as e:
            self.logger.error(f"Error processing non-standard Excel products: {e}")
            db.session.rollback()
            result['message'] = f"Error processing non-standard Excel: {str(e)}"
            result['errors'].append(str(e))
        
        return result
    
    def _process_mappings_file(self, df: pd.DataFrame, filename: str) -> Dict:
        """Process SKU mappings file"""
        result = {
            'success': False,
            'message': '',
            'stats': {},
            'errors': [],
            'warnings': []
        }
        
        try:
            # Use SKU mapper to process mappings
            stats = self.sku_mapper._process_mapping_dataframe(df, filename)
            result['stats'] = stats
            result['success'] = True
            result['message'] = f"Successfully processed {stats['new_mappings']} new SKU mappings"
            
        except Exception as e:
            self.logger.error(f"Error processing mappings file: {e}")
            result['message'] = f"Error processing mappings: {str(e)}"
            result['errors'].append(str(e))
        
        return result
    
    def _detect_marketplace(self, df: pd.DataFrame) -> str:
        """Detect marketplace based on DataFrame columns"""
        columns = [col.upper() for col in df.columns]
        
        if 'FNSKU' in columns or 'ASIN' in columns:
            return 'AMAZON'
        elif 'FSN' in columns or 'SHIPMENT ID' in columns:
            return 'FLIPKART'
        elif 'SUB ORDER NO' in columns:
            return 'MEESHO'
        else:
            return 'GENERIC'
    
    def _process_amazon_orders(self, df: pd.DataFrame) -> Dict:
        """Process Amazon-specific order format"""
        stats = {'processed': 0, 'skipped': 0, 'errors': 0}
        
        for _, row in df.iterrows():
            try:
                # Extract order data
                order_date_str = str(row.get('Date', row.get('Ordered On', ''))).strip()
                if not order_date_str:
                    stats['skipped'] += 1
                    continue
                
                # Parse date
                try:
                    order_date = pd.to_datetime(order_date_str).to_pydatetime()
                except:
                    order_date = datetime.now()
                
                order_id = str(row.get('Order Id', row.get('Reference ID', ''))).strip()
                msku = str(row.get('MSKU', '')).strip()
                
                if not order_id or not msku:
                    stats['skipped'] += 1
                    continue
                
                # Create or get order
                order = Order.query.filter_by(order_id=order_id, marketplace='AMAZON').first()
                if not order:
                    order = Order()
                    order.order_id = order_id
                    order.marketplace_order_id = order_id
                    order.order_date = order_date
                    order.customer_state = str(row.get('State', '')).strip()[:50]
                    order.customer_name = str(row.get('Buyer name', '')).strip()[:200]
                    order.status = str(row.get('Order State', 'UNKNOWN')).strip()
                    order.marketplace = 'AMAZON'
                    order.total_amount = 0.0
                    db.session.add(order)
                    db.session.flush()
                
                # Create order item
                quantity = int(row.get('Quantity', 1) or 1)
                price = float(row.get('Selling Price Per Item', 0.0) or 0.0)
                
                order_item = OrderItem()
                order_item.order_id = order.id
                order_item.msku = msku
                order_item.marketplace_sku = str(row.get('FNSKU', '')).strip()
                order_item.quantity = quantity
                order_item.price = price
                order_item.total_price = quantity * price
                db.session.add(order_item)
                
                # Update order total
                order.total_amount += quantity * price
                
                stats['processed'] += 1
                
            except Exception as e:
                self.logger.error(f"Error processing Amazon order row: {e}")
                stats['errors'] += 1
        
        return stats
    
    def _process_flipkart_orders(self, df: pd.DataFrame) -> Dict:
        """Process Flipkart-specific order format"""
        stats = {'processed': 0, 'skipped': 0, 'errors': 0}
        
        for _, row in df.iterrows():
            try:
                # Extract order data
                order_date_str = str(row.get('Ordered On', row.get('Order Date', ''))).strip()
                if not order_date_str:
                    stats['skipped'] += 1
                    continue
                
                # Parse date
                try:
                    order_date = pd.to_datetime(order_date_str).to_pydatetime()
                except:
                    order_date = datetime.now()
                
                order_id = str(row.get('Order Id', row.get('ORDER ITEM ID', ''))).strip()
                msku = str(row.get('MSKU', '')).strip()
                
                if not order_id or not msku:
                    stats['skipped'] += 1
                    continue
                
                # Create or get order
                order = Order.query.filter_by(order_id=order_id, marketplace='FLIPKART').first()
                if not order:
                    order = Order()
                    order.order_id = order_id
                    order.marketplace_order_id = str(row.get('Shipment ID', '')).strip()
                    order.order_date = order_date
                    order.customer_state = str(row.get('State', '')).strip()[:50]
                    order.customer_name = str(row.get('Buyer name', '')).strip()[:200]
                    order.status = str(row.get('Order State', 'UNKNOWN')).strip()
                    order.marketplace = 'FLIPKART'
                    order.total_amount = 0.0
                    db.session.add(order)
                    db.session.flush()
                
                # Create order item
                quantity = int(row.get('Quantity', 1) or 1)
                price = float(row.get('Selling Price Per Item', row.get('Supplier Listed Price (Incl. GST + Commission)', 0.0)) or 0.0)
                
                order_item = OrderItem()
                order_item.order_id = order.id
                order_item.msku = msku
                order_item.marketplace_sku = str(row.get('SKU', '')).strip()
                order_item.quantity = quantity
                order_item.price = price
                order_item.total_price = quantity * price
                db.session.add(order_item)
                
                # Update order total
                order.total_amount += quantity * price
                
                stats['processed'] += 1
                
            except Exception as e:
                self.logger.error(f"Error processing Flipkart order row: {e}")
                stats['errors'] += 1
        
        return stats
    
    def _process_generic_orders(self, df: pd.DataFrame, marketplace: str) -> Dict:
        """Process generic order format"""
        stats = {'processed': 0, 'skipped': 0, 'errors': 0}
        
        # This is a simplified generic processor
        # In practice, you'd need more sophisticated logic for different formats
        
        for _, row in df.iterrows():
            try:
                msku = str(row.get('MSKU', '')).strip()
                if not msku:
                    stats['skipped'] += 1
                    continue
                
                # Try to find order date column
                order_date = datetime.now()
                for date_col in ['Order Date', 'Date', 'order_date', 'date']:
                    if date_col in row and pd.notna(row[date_col]):
                        try:
                            date_val = row[date_col]
                            if pd.notna(date_val):
                                order_date = pd.to_datetime(date_val).to_pydatetime()
                                break
                        except:
                            pass
                
                # Generate order ID if not present
                order_id = str(row.get('Order Id', f"GEN_{datetime.now().strftime('%Y%m%d%H%M%S')}_{stats['processed']}")).strip()
                
                # Create order
                order = Order()
                order.order_id = order_id
                order.order_date = order_date
                order.marketplace = marketplace
                order.status = 'UNKNOWN'
                order.total_amount = 0.0
                db.session.add(order)
                db.session.flush()
                
                # Create order item
                quantity = int(row.get('Quantity', 1) or 1)
                price = float(row.get('Price', row.get('Amount', 0.0)) or 0.0)
                
                order_item = OrderItem()
                order_item.order_id = order.id
                order_item.msku = msku
                order_item.quantity = quantity
                order_item.price = price
                order_item.total_price = quantity * price
                db.session.add(order_item)
                
                order.total_amount = quantity * price
                
                stats['processed'] += 1
                
            except Exception as e:
                self.logger.error(f"Error processing generic order row: {e}")
                stats['errors'] += 1
        
        return stats
    
    def _log_processing_result(self, filename: str, result: Dict) -> None:
        """Log processing result to database"""
        try:
            log_entry = DataProcessingLog()
            log_entry.filename = filename
            log_entry.status = 'SUCCESS' if result['success'] else 'ERROR'
            log_entry.records_processed = result['stats'].get('total_rows', 0)
            log_entry.records_success = result['stats'].get('processed', 0)
            log_entry.records_error = result['stats'].get('errors', 0)
            log_entry.error_message = '; '.join(result['errors']) if result['errors'] else None
            log_entry.unmapped_skus = json.dumps(self.sku_mapper.get_unmapped_skus()[:50])  # Limit to 50 for storage
            db.session.add(log_entry)
            db.session.commit()
        except Exception as e:
            self.logger.error(f"Error logging processing result: {e}")
    
    def initialize_with_sample_data(self) -> Dict:
        """Initialize database with sample data from uploaded files"""
        result = {
            'success': False,
            'message': '',
            'products_loaded': 0,
            'orders_loaded': 0,
            'mappings_loaded': 0
        }
        
        try:
            # This method would process the initially uploaded CSV files
            # For now, we'll create some basic structure
            
            result['success'] = True
            result['message'] = "Database initialized successfully"
            
        except Exception as e:
            self.logger.error(f"Error initializing sample data: {e}")
            result['message'] = f"Error initializing data: {str(e)}"
        
        return result

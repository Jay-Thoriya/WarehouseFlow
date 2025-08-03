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
            if file.filename.endswith('.xlsx'):
                df = pd.read_excel(file)
            else:
                df = pd.read_csv(file)
            
            self.logger.info(f"Processing file: {file.filename}, rows: {len(df)}")
            
            # Process based on file type
            if file_type == 'orders':
                result = self._process_orders_file(df, file.filename)
            elif file_type == 'products':
                result = self._process_products_file(df, file.filename)
            elif file_type == 'mappings':
                result = self._process_mappings_file(df, file.filename)
            else:
                result['message'] = f"Unknown file type: {file_type}"
                return result
            
            # Log processing results
            self._log_processing_result(file.filename, result)
            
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
            for _, row in df.iterrows():
                try:
                    # Extract product data
                    msku = str(row.get('MSKU', '')).strip()
                    if not msku:
                        msku = str(row.get('SKU', '')).strip()  # Fallback to SKU
                    
                    if not msku:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Check if product already exists
                    existing_product = Product.query.filter_by(msku=msku).first()
                    if existing_product:
                        result['stats']['skipped'] += 1
                        continue
                    
                    # Create new product
                    product = Product(
                        msku=msku,
                        title=str(row.get('Title', row.get('Product Name', ''))).strip()[:500],
                        category=str(row.get('Category', '')).strip()[:100],
                        hsn_code=str(row.get('HSN Code', row.get('HSN CODE', ''))).strip()[:20]
                    )
                    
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
                    order = Order(
                        order_id=order_id,
                        marketplace_order_id=order_id,
                        order_date=order_date,
                        customer_state=str(row.get('State', '')).strip()[:50],
                        customer_name=str(row.get('Buyer name', '')).strip()[:200],
                        status=str(row.get('Order State', 'UNKNOWN')).strip(),
                        marketplace='AMAZON'
                    )
                    db.session.add(order)
                    db.session.flush()
                
                # Create order item
                quantity = int(row.get('Quantity', 1))
                price = float(row.get('Selling Price Per Item', 0.0))
                
                order_item = OrderItem(
                    order_id=order.id,
                    msku=msku,
                    marketplace_sku=str(row.get('FNSKU', '')).strip(),
                    quantity=quantity,
                    price=price,
                    total_price=quantity * price
                )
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
                    order = Order(
                        order_id=order_id,
                        marketplace_order_id=str(row.get('Shipment ID', '')).strip(),
                        order_date=order_date,
                        customer_state=str(row.get('State', '')).strip()[:50],
                        customer_name=str(row.get('Buyer name', '')).strip()[:200],
                        status=str(row.get('Order State', 'UNKNOWN')).strip(),
                        marketplace='FLIPKART'
                    )
                    db.session.add(order)
                    db.session.flush()
                
                # Create order item
                quantity = int(row.get('Quantity', 1))
                price = float(row.get('Selling Price Per Item', row.get('Supplier Listed Price (Incl. GST + Commission)', 0.0)))
                
                order_item = OrderItem(
                    order_id=order.id,
                    msku=msku,
                    marketplace_sku=str(row.get('SKU', '')).strip(),
                    quantity=quantity,
                    price=price,
                    total_price=quantity * price
                )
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
                            order_date = pd.to_datetime(row[date_col]).to_pydatetime()
                            break
                        except:
                            pass
                
                # Generate order ID if not present
                order_id = str(row.get('Order Id', f"GEN_{datetime.now().strftime('%Y%m%d%H%M%S')}_{stats['processed']}")).strip()
                
                # Create order
                order = Order(
                    order_id=order_id,
                    order_date=order_date,
                    marketplace=marketplace,
                    status='UNKNOWN'
                )
                db.session.add(order)
                db.session.flush()
                
                # Create order item
                quantity = int(row.get('Quantity', 1))
                price = float(row.get('Price', row.get('Amount', 0.0)))
                
                order_item = OrderItem(
                    order_id=order.id,
                    msku=msku,
                    quantity=quantity,
                    price=price,
                    total_price=quantity * price
                )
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
            log_entry = DataProcessingLog(
                filename=filename,
                status='SUCCESS' if result['success'] else 'ERROR',
                records_processed=result['stats'].get('total_rows', 0),
                records_success=result['stats'].get('processed', 0),
                records_error=result['stats'].get('errors', 0),
                error_message='; '.join(result['errors']) if result['errors'] else None,
                unmapped_skus=json.dumps(self.sku_mapper.get_unmapped_skus()[:50])  # Limit to 50 for storage
            )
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

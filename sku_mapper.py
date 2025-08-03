import pandas as pd
import logging
import json
from typing import Dict, List, Tuple, Optional
import models  # Import the models module instead of specific models

class SKUMappingTool:
    """
    A comprehensive SKU mapping tool that handles different marketplace formats
    and maps marketplace SKUs to Master SKUs (MSKUs)
    """
    
    def __init__(self):
        self.sku_mapping_cache = {}
        self.unmapped_skus = set()
        self.logger = logging.getLogger(__name__)
        # Don't load mapping cache in constructor to avoid circular import issues
        # It will be loaded on first use
    
    def _load_mapping_cache(self) -> None:
        """Load SKU mappings from database into memory cache for faster lookups"""
        try:
            mappings = models.SKUMapping.query.all()
            for mapping in mappings:
                cache_key = f"{mapping.marketplace_sku}_{mapping.marketplace or 'UNKNOWN'}"
                self.sku_mapping_cache[cache_key] = mapping.msku
            
            self.logger.info(f"Loaded {len(self.sku_mapping_cache)} SKU mappings into cache")
        except Exception as e:
            self.logger.error(f"Error loading SKU mapping cache: {e}")
    
    def load_sku_mappings_from_csv(self, csv_files: List[str]) -> Dict[str, int]:
        """
        Load SKU mappings from CSV files and store in database
        
        Args:
            csv_files: List of CSV file paths containing SKU mappings
            
        Returns:
            Dictionary with processing statistics
        """
        stats = {'total_processed': 0, 'new_mappings': 0, 'errors': 0}
        
        for csv_file in csv_files:
            try:
                df = pd.read_csv(csv_file)
                file_stats = self._process_mapping_dataframe(df, csv_file)
                
                # Update overall stats
                for key in stats:
                    stats[key] += file_stats.get(key, 0)
                    
            except Exception as e:
                self.logger.error(f"Error processing mapping file {csv_file}: {e}")
                stats['errors'] += 1
        
        # Refresh cache after loading new mappings
        self._load_mapping_cache()
        return stats
    
    def _process_mapping_dataframe(self, df: pd.DataFrame, source_file: str) -> Dict[str, int]:
        """Process a single mapping dataframe and extract SKU mappings"""
        # Load mapping cache if it's empty
        if not self.sku_mapping_cache:
            self._load_mapping_cache()
            
        stats = {'total_processed': 0, 'new_mappings': 0, 'errors': 0}
        
        try:
            # Handle different CSV formats based on columns
            if 'SKU' in df.columns and 'Product' in df.columns:
                # Flipkart format
                mappings = self._extract_flipkart_mappings(df)
            elif 'MSKU' in df.columns and 'FNSKU' in df.columns:
                # Amazon format
                mappings = self._extract_amazon_mappings(df)
            else:
                # Generic format - try to auto-detect columns
                mappings = self._extract_generic_mappings(df)
            
            # Store mappings in database
            for mapping_data in mappings:
                try:
                    # Check if mapping already exists
                    existing = models.SKUMapping.query.filter_by(
                        marketplace_sku=mapping_data['sku'],
                        marketplace=mapping_data.get('marketplace', 'UNKNOWN')
                    ).first()
                    
                    if not existing:
                        new_mapping = models.SKUMapping()
                        new_mapping.marketplace_sku = mapping_data['sku']
                        new_mapping.msku = mapping_data['msku']
                        new_mapping.marketplace = mapping_data.get('marketplace', 'UNKNOWN')
                        new_mapping.fsn = mapping_data.get('fsn')
                        new_mapping.asin = mapping_data.get('asin')
                        models.db.session.add(new_mapping)
                        stats['new_mappings'] += 1
                    
                    stats['total_processed'] += 1
                    
                except Exception as e:
                    self.logger.error(f"Error storing mapping {mapping_data}: {e}")
                    stats['errors'] += 1
            
            models.db.session.commit()
            self.logger.info(f"Processed {source_file}: {stats}")
            
        except Exception as e:
            self.logger.error(f"Error processing dataframe from {source_file}: {e}")
            models.db.session.rollback()
            stats['errors'] += 1
        
        return stats
    
    def _extract_flipkart_mappings(self, df: pd.DataFrame) -> List[Dict]:
        """Extract SKU mappings from Flipkart format CSV"""
        mappings = []
        
        for _, row in df.iterrows():
            try:
                sku = str(row.get('SKU', '')).strip()
                msku = str(row.get('SKU', '')).strip()  # In some cases, SKU might be the MSKU
                fsn = str(row.get('FSN', '')).strip() if 'FSN' in row else None
                
                if sku and msku:
                    mappings.append({
                        'sku': sku,
                        'msku': msku,
                        'marketplace': 'FLIPKART',
                        'fsn': fsn
                    })
            except Exception as e:
                self.logger.error(f"Error extracting Flipkart mapping from row: {e}")
        
        return mappings
    
    def _extract_amazon_mappings(self, df: pd.DataFrame) -> List[Dict]:
        """Extract SKU mappings from Amazon format CSV"""
        mappings = []
        
        for _, row in df.iterrows():
            try:
                fnsku = str(row.get('FNSKU', '')).strip()
                msku = str(row.get('MSKU', '')).strip()
                asin = str(row.get('ASIN', '')).strip() if 'ASIN' in row else None
                
                if fnsku and msku:
                    mappings.append({
                        'sku': fnsku,
                        'msku': msku,
                        'marketplace': 'AMAZON',
                        'asin': asin
                    })
            except Exception as e:
                self.logger.error(f"Error extracting Amazon mapping from row: {e}")
        
        return mappings
    
    def _extract_generic_mappings(self, df: pd.DataFrame) -> List[Dict]:
        """Extract SKU mappings from generic CSV format"""
        mappings = []
        
        # Try to identify SKU and MSKU columns
        possible_sku_cols = ['SKU', 'sku', 'marketplace_sku', 'product_sku']
        possible_msku_cols = ['MSKU', 'msku', 'master_sku', 'parent_sku']
        
        sku_col = None
        msku_col = None
        
        for col in df.columns:
            if col in possible_sku_cols:
                sku_col = col
            if col in possible_msku_cols:
                msku_col = col
        
        if not sku_col or not msku_col:
            self.logger.warning("Could not identify SKU and MSKU columns in generic format")
            return mappings
        
        for _, row in df.iterrows():
            try:
                sku = str(row.get(sku_col, '')).strip()
                msku = str(row.get(msku_col, '')).strip()
                
                if sku and msku:
                    mappings.append({
                        'sku': sku,
                        'msku': msku,
                        'marketplace': 'GENERIC'
                    })
            except Exception as e:
                self.logger.error(f"Error extracting generic mapping from row: {e}")
        
        return mappings
    
    def map_sku_to_msku(self, sku: str, marketplace: str = 'UNKNOWN') -> Optional[str]:
        """
        Map a marketplace SKU to Master SKU (MSKU)
        
        Args:
            sku: Marketplace SKU to map
            marketplace: Marketplace identifier (AMAZON, FLIPKART, etc.)
            
        Returns:
            Mapped MSKU or None if not found
        """
        if not sku:
            return None
            
        # Load mapping cache if it's empty
        if not self.sku_mapping_cache:
            self._load_mapping_cache()
        
        # Clean the SKU
        sku = str(sku).strip()
        
        # Try exact match with marketplace
        cache_key = f"{sku}_{marketplace}"
        if cache_key in self.sku_mapping_cache:
            return self.sku_mapping_cache[cache_key]
        
        # Try exact match without marketplace
        for cached_key, msku in self.sku_mapping_cache.items():
            if cached_key.startswith(f"{sku}_"):
                return msku
        
        # If not found, add to unmapped SKUs for reporting
        self.unmapped_skus.add(f"{sku} ({marketplace})")
        return None
    
    def clean_order_data(self, df: pd.DataFrame, marketplace: str = 'UNKNOWN') -> Tuple[pd.DataFrame, Dict]:
        """
        Clean order data by mapping SKUs to MSKUs
        
        Args:
            df: DataFrame containing order data
            marketplace: Marketplace identifier
            
        Returns:
            Tuple of (cleaned_dataframe, processing_stats)
        """
        # Load mapping cache if it's empty
        if not self.sku_mapping_cache:
            self._load_mapping_cache()
            
        stats = {
            'total_rows': len(df),
            'mapped_skus': 0,
            'unmapped_skus': 0,
            'errors': 0
        }
        
        # Identify SKU column
        sku_columns = ['SKU', 'sku', 'marketplace_sku', 'product_sku', 'FNSKU']
        sku_col = None
        
        for col in df.columns:
            if col in sku_columns:
                sku_col = col
                break
        
        if not sku_col:
            self.logger.error("Could not identify SKU column in order data")
            return df, stats
        
        # Add MSKU column
        df['MSKU'] = None
        
        for idx, row in df.iterrows():
            try:
                sku = str(row.get(sku_col, '')).strip()
                msku = self.map_sku_to_msku(sku, marketplace) if sku else None
                
                if msku:
                    df.at[idx, 'MSKU'] = msku
                    stats['mapped_skus'] += 1
                else:
                    stats['unmapped_skus'] += 1
                    
            except Exception as e:
                self.logger.error(f"Error processing row {idx}: {e}")
                stats['errors'] += 1
        
        return df, stats
    
    def get_unmapped_skus(self) -> List[str]:
        """Get list of unmapped SKUs encountered during processing"""
        # Load mapping cache if it's empty
        if not self.sku_mapping_cache:
            self._load_mapping_cache()
            
        return list(self.unmapped_skus)
    
    def clear_unmapped_skus(self) -> None:
        """Clear the unmapped SKUs cache"""
        self.unmapped_skus.clear()
    
    def validate_sku_format(self, sku: str, marketplace: str = 'UNKNOWN') -> bool:
        """
        Validate SKU format based on marketplace rules
        
        Args:
            sku: SKU to validate
            marketplace: Marketplace identifier
            
        Returns:
            True if SKU format is valid
        """
        if not sku or not isinstance(sku, str):
            return False
        
        sku = sku.strip()
        
        if marketplace == 'AMAZON':
            # Amazon FNSKU format: X + 9 alphanumeric characters
            return len(sku) == 10 and sku.startswith('X') and sku[1:].isalnum()
        elif marketplace == 'FLIPKART':
            # Flipkart FSN format: varies but typically alphanumeric
            return len(sku) >= 8 and sku.replace('_', '').replace('-', '').isalnum()
        else:
            # Generic validation - just check if it's non-empty alphanumeric
            return len(sku) >= 3 and sku.replace('_', '').replace('-', '').isalnum()

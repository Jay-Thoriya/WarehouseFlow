from datetime import datetime
from sqlalchemy import Index

# These will be set by app.py
db = None
Product = None
SKUMapping = None
Order = None
OrderItem = None
DataProcessingLog = None
Return = None

# Define models with deferred initialization
def init_models(db_instance):
    global db, Product, SKUMapping, Order, OrderItem, DataProcessingLog, Return
    db = db_instance
    
    class Product(db.Model):
        __tablename__ = 'products'
        
        id = db.Column(db.Integer, primary_key=True)
        msku = db.Column(db.String(100), unique=True, nullable=False, index=True)
        title = db.Column(db.Text, nullable=True)
        category = db.Column(db.String(100), nullable=True)
        hsn_code = db.Column(db.String(20), nullable=True)
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
        
        # Relationships
        sku_mappings = db.relationship('SKUMapping', backref='product', lazy=True)
        order_items = db.relationship('OrderItem', backref='product', lazy=True)

    class SKUMapping(db.Model):
        __tablename__ = 'sku_mappings'
        
        id = db.Column(db.Integer, primary_key=True)
        marketplace_sku = db.Column(db.String(100), nullable=False, index=True)
        msku = db.Column(db.String(100), db.ForeignKey('products.msku'), nullable=False)
        marketplace = db.Column(db.String(50), nullable=True)  # FK, Amazon, etc.
        fsn = db.Column(db.String(100), nullable=True)  # Flipkart specific
        asin = db.Column(db.String(20), nullable=True)  # Amazon specific
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        
        # Create composite index for faster lookups
        __table_args__ = (Index('idx_sku_marketplace', 'marketplace_sku', 'marketplace'),)

    class Order(db.Model):
        __tablename__ = 'orders'
        
        id = db.Column(db.Integer, primary_key=True)
        order_id = db.Column(db.String(100), nullable=False, index=True)
        marketplace_order_id = db.Column(db.String(100), nullable=True)
        order_date = db.Column(db.DateTime, nullable=False, index=True)
        customer_state = db.Column(db.String(50), nullable=True)
        customer_name = db.Column(db.String(200), nullable=True)
        status = db.Column(db.String(50), nullable=True)  # DELIVERED, CANCELLED, etc.
        marketplace = db.Column(db.String(50), nullable=True)
        total_amount = db.Column(db.Float, default=0.0)
        created_at = db.Column(db.DateTime, default=datetime.utcnow)
        
        # Relationships
        order_items = db.relationship('OrderItem', backref='order', lazy=True, cascade='all, delete-orphan')

    class OrderItem(db.Model):
        __tablename__ = 'order_items'
        
        id = db.Column(db.Integer, primary_key=True)
        order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
        msku = db.Column(db.String(100), db.ForeignKey('products.msku'), nullable=False)
        marketplace_sku = db.Column(db.String(100), nullable=True)
        quantity = db.Column(db.Integer, default=1)
        price = db.Column(db.Float, default=0.0)
        total_price = db.Column(db.Float, default=0.0)
        
        # Create composite index
        __table_args__ = (Index('idx_order_msku', 'order_id', 'msku'),)

    class DataProcessingLog(db.Model):
        __tablename__ = 'processing_logs'
        
        id = db.Column(db.Integer, primary_key=True)
        filename = db.Column(db.String(200), nullable=False)
        processing_date = db.Column(db.DateTime, default=datetime.utcnow)
        status = db.Column(db.String(20), nullable=False)  # SUCCESS, ERROR, WARNING
        records_processed = db.Column(db.Integer, default=0)
        records_success = db.Column(db.Integer, default=0)
        records_error = db.Column(db.Integer, default=0)
        error_message = db.Column(db.Text, nullable=True)
        unmapped_skus = db.Column(db.Text, nullable=True)  # JSON string of unmapped SKUs

    class Return(db.Model):
        __tablename__ = 'returns'
        
        id = db.Column(db.Integer, primary_key=True)
        order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False)
        return_date = db.Column(db.DateTime, default=datetime.utcnow)
        reason = db.Column(db.String(200), nullable=True)
        status = db.Column(db.String(50), nullable=True)
        quantity = db.Column(db.Integer, default=1)
        
        # Relationships
        order = db.relationship('Order', backref='returns', lazy=True)
        
    # Set global model references
    globals()['Product'] = Product
    globals()['SKUMapping'] = SKUMapping
    globals()['Order'] = Order
    globals()['OrderItem'] = OrderItem
    globals()['DataProcessingLog'] = DataProcessingLog
    globals()['Return'] = Return
    
    return Product, SKUMapping, Order, OrderItem, DataProcessingLog, Return

import os
import json
from flask import render_template, request, jsonify, flash, redirect, url_for, send_file
from werkzeug.utils import secure_filename
from sqlalchemy import func, desc
from datetime import datetime, timedelta
import pandas as pd

from app import app, db
from models import Product, Order, OrderItem, SKUMapping, DataProcessingLog, Return
from data_processor import DataProcessor
from sku_mapper import SKUMappingTool

# Initialize processors
data_processor = DataProcessor()
sku_mapper = SKUMappingTool()

ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    """Dashboard home page"""
    try:
        # Get key metrics
        total_products = Product.query.count()
        total_orders = Order.query.count()
        total_mappings = SKUMapping.query.count()
        
        # Get recent orders
        recent_orders = Order.query.order_by(desc(Order.order_date)).limit(5).all()
        
        # Get top products (by order count in last 30 days)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        top_products = db.session.query(
            Product.msku,
            Product.title,
            func.sum(OrderItem.quantity).label('total_quantity'),
            func.count(OrderItem.id).label('order_count')
        ).join(OrderItem).join(Order).filter(
            Order.order_date >= thirty_days_ago
        ).group_by(Product.msku, Product.title).order_by(
            desc(func.sum(OrderItem.quantity))
        ).limit(10).all()
        
        # Get sales by marketplace
        marketplace_sales = db.session.query(
            Order.marketplace,
            func.count(Order.id).label('order_count'),
            func.sum(Order.total_amount).label('total_amount')
        ).filter(Order.marketplace.isnot(None)).group_by(Order.marketplace).all()
        
        # Convert marketplace_sales to a serializable format
        marketplace_sales_data = []
        for row in marketplace_sales:
            marketplace_sales_data.append({
                'marketplace': row.marketplace or 'Unknown',
                'order_count': row.order_count or 0,
                'total_amount': float(row.total_amount or 0)
            })
        
        # Convert top_products to a serializable format
        top_products_data = []
        for row in top_products:
            top_products_data.append({
                'msku': row.msku or 'Unknown',
                'title': row.title or 'Unknown Product',
                'total_quantity': int(row.total_quantity or 0),
                'order_count': int(row.order_count or 0)
            })

        return render_template('index.html',
                             total_products=total_products,
                             total_orders=total_orders,
                             total_mappings=total_mappings,
                             recent_orders=recent_orders,
                             top_products=top_products_data,
                             marketplace_sales=marketplace_sales_data)
    except Exception as e:
        app.logger.error(f"Error loading dashboard: {e}")
        flash(f"Error loading dashboard: {str(e)}", 'error')
        return render_template('index.html',
                             total_products=0,
                             total_orders=0,
                             total_mappings=0,
                             recent_orders=[],
                             top_products=[],
                             marketplace_sales=[])

@app.route('/upload')
def upload():
    """File upload page"""
    return render_template('upload.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file uploads"""
    try:
        if 'file' not in request.files:
            flash('No file selected', 'error')
            return redirect(request.url)
        
        file = request.files['file']
        file_type = request.form.get('file_type', 'orders')
        
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
        
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            
            # Process the file
            result = data_processor.process_uploaded_file(file, file_type)
            
            if result['success']:
                flash(f"File processed successfully: {result['message']}", 'success')
                if result.get('warnings'):
                    for warning in result['warnings'][:5]:  # Show max 5 warnings
                        flash(warning, 'warning')
            else:
                flash(f"Error processing file: {result['message']}", 'error')
                for error in result.get('errors', [])[:3]:  # Show max 3 errors
                    flash(error, 'error')
            
            return redirect(url_for('upload'))
        else:
            flash('Invalid file type. Please upload CSV or Excel files only.', 'error')
            return redirect(request.url)
            
    except Exception as e:
        app.logger.error(f"Error uploading file: {e}")
        flash(f"Error uploading file: {str(e)}", 'error')
        return redirect(url_for('upload'))

@app.route('/dashboard')
def dashboard():
    """Analytics dashboard"""
    try:
        # Get date range from query parameters
        days = int(request.args.get('days', 30))
        start_date = datetime.now() - timedelta(days=days)
        
        # Sales over time
        daily_sales = db.session.query(
            func.date(Order.order_date).label('date'),
            func.count(Order.id).label('orders'),
            func.sum(Order.total_amount).label('revenue')
        ).filter(Order.order_date >= start_date).group_by(
            func.date(Order.order_date)
        ).order_by('date').all()
        
        # Top products
        top_products = db.session.query(
            Product.msku,
            Product.title,
            func.sum(OrderItem.quantity).label('total_quantity'),
            func.sum(OrderItem.total_price).label('total_revenue')
        ).join(OrderItem).join(Order).filter(
            Order.order_date >= start_date
        ).group_by(Product.msku, Product.title).order_by(
            desc(func.sum(OrderItem.quantity))
        ).limit(20).all()
        
        # Sales by marketplace
        marketplace_data = db.session.query(
            Order.marketplace,
            func.count(Order.id).label('orders'),
            func.sum(Order.total_amount).label('revenue')
        ).filter(
            Order.order_date >= start_date,
            Order.marketplace.isnot(None)
        ).group_by(Order.marketplace).all()
        
        # Sales by state
        state_data = db.session.query(
            Order.customer_state,
            func.count(Order.id).label('orders'),
            func.sum(Order.total_amount).label('revenue')
        ).filter(
            Order.order_date >= start_date,
            Order.customer_state.isnot(None)
        ).group_by(Order.customer_state).order_by(
            desc(func.count(Order.id))
        ).limit(15).all()
        
        return render_template('dashboard.html',
                             daily_sales=daily_sales,
                             top_products=top_products,
                             marketplace_data=marketplace_data,
                             state_data=state_data,
                             days=days)
                             
    except Exception as e:
        app.logger.error(f"Error loading dashboard: {e}")
        flash(f"Error loading dashboard: {str(e)}", 'error')
        return render_template('dashboard.html')

@app.route('/products')
def products():
    """Products listing page"""
    try:
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '')
        
        query = Product.query
        
        if search:
            query = query.filter(
                db.or_(
                    Product.msku.contains(search),
                    Product.title.contains(search)
                )
            )
        
        products = query.order_by(Product.created_at.desc()).paginate(
            page=page, per_page=50, error_out=False
        )
        
        return render_template('products.html', products=products, search=search)
        
    except Exception as e:
        app.logger.error(f"Error loading products: {e}")
        flash(f"Error loading products: {str(e)}", 'error')
        return render_template('products.html')

@app.route('/orders')
def orders():
    """Orders listing page"""
    try:
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '')
        marketplace = request.args.get('marketplace', '')
        status = request.args.get('status', '')
        
        query = Order.query
        
        if search:
            query = query.filter(
                db.or_(
                    Order.order_id.contains(search),
                    Order.customer_name.contains(search)
                )
            )
        
        if marketplace:
            query = query.filter(Order.marketplace == marketplace)
        
        if status:
            query = query.filter(Order.status == status)
        
        orders = query.order_by(Order.order_date.desc()).paginate(
            page=page, per_page=50, error_out=False
        )
        
        # Get filter options
        marketplaces = db.session.query(Order.marketplace).filter(
            Order.marketplace.isnot(None)
        ).distinct().all()
        statuses = db.session.query(Order.status).filter(
            Order.status.isnot(None)
        ).distinct().all()
        
        return render_template('orders.html',
                             orders=orders,
                             search=search,
                             marketplace=marketplace,
                             status=status,
                             marketplaces=[m[0] for m in marketplaces],
                             statuses=[s[0] for s in statuses])
                             
    except Exception as e:
        app.logger.error(f"Error loading orders: {e}")
        flash(f"Error loading orders: {str(e)}", 'error')
        return render_template('orders.html')

@app.route('/api/dashboard/sales-chart')
def api_sales_chart():
    """API endpoint for sales chart data"""
    try:
        days = int(request.args.get('days', 30))
        start_date = datetime.now() - timedelta(days=days)
        
        daily_sales = db.session.query(
            func.date(Order.order_date).label('date'),
            func.count(Order.id).label('orders'),
            func.sum(Order.total_amount).label('revenue')
        ).filter(Order.order_date >= start_date).group_by(
            func.date(Order.order_date)
        ).order_by('date').all()
        
        chart_data = {
            'labels': [str(row.date) for row in daily_sales],
            'orders': [row.orders for row in daily_sales],
            'revenue': [float(row.revenue) if row.revenue else 0 for row in daily_sales]
        }
        
        return jsonify(chart_data)
        
    except Exception as e:
        app.logger.error(f"Error getting sales chart data: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/dashboard/marketplace-chart')
def api_marketplace_chart():
    """API endpoint for marketplace chart data"""
    try:
        days = int(request.args.get('days', 30))
        start_date = datetime.now() - timedelta(days=days)
        
        marketplace_data = db.session.query(
            Order.marketplace,
            func.count(Order.id).label('orders'),
            func.sum(Order.total_amount).label('revenue')
        ).filter(
            Order.order_date >= start_date,
            Order.marketplace.isnot(None)
        ).group_by(Order.marketplace).all()
        
        chart_data = {
            'labels': [row.marketplace for row in marketplace_data],
            'orders': [row.orders for row in marketplace_data],
            'revenue': [float(row.revenue) if row.revenue else 0 for row in marketplace_data]
        }
        
        return jsonify(chart_data)
        
    except Exception as e:
        app.logger.error(f"Error getting marketplace chart data: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/export/products')
def export_products():
    """Export products to CSV"""
    try:
        products = Product.query.all()
        
        data = []
        for product in products:
            data.append({
                'MSKU': product.msku,
                'Title': product.title,
                'Category': product.category,
                'HSN Code': product.hsn_code,
                'Created At': product.created_at.strftime('%Y-%m-%d %H:%M:%S')
            })
        
        df = pd.DataFrame(data)
        filename = f"products_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        df.to_csv(filepath, index=False)
        
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        app.logger.error(f"Error exporting products: {e}")
        flash(f"Error exporting products: {str(e)}", 'error')
        return redirect(url_for('products'))

@app.route('/export/orders')
def export_orders():
    """Export orders to CSV"""
    try:
        orders = db.session.query(Order, OrderItem, Product).join(
            OrderItem
        ).join(Product).all()
        
        data = []
        for order, order_item, product in orders:
            data.append({
                'Order ID': order.order_id,
                'Order Date': order.order_date.strftime('%Y-%m-%d'),
                'MSKU': order_item.msku,
                'Product Title': product.title,
                'Quantity': order_item.quantity,
                'Price': order_item.price,
                'Total Price': order_item.total_price,
                'Customer State': order.customer_state,
                'Marketplace': order.marketplace,
                'Status': order.status
            })
        
        df = pd.DataFrame(data)
        filename = f"orders_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        df.to_csv(filepath, index=False)
        
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        app.logger.error(f"Error exporting orders: {e}")
        flash(f"Error exporting orders: {str(e)}", 'error')
        return redirect(url_for('orders'))

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return render_template('500.html'), 500

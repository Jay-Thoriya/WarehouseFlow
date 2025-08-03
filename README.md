# Warehouse Management System (WMS)

## Overview

This is a comprehensive Warehouse Management System built with Flask and SQLAlchemy that processes marketplace sales data, manages product catalogs, and provides analytics dashboards. The system handles SKU mapping between different marketplaces (Amazon, Flipkart, etc.) and master SKUs, processes order data from CSV/Excel uploads, and provides a web interface for data visualization and management.

The application is designed to help businesses consolidate sales data from multiple marketplaces into a unified system with proper product mapping and analytics capabilities.

## Features

- **Product Management**: Maintain a master catalog of products with unique SKUs
- **SKU Mapping**: Map marketplace-specific SKUs to master SKUs
- **Order Processing**: Import and process orders from various marketplaces
- **Data Analytics**: Visualize sales trends, marketplace distribution, and geographic data
- **File Upload System**: Support for CSV and Excel file uploads
- **Responsive Dashboard**: Interactive charts and tables for data analysis

## System Architecture

### Backend
- **Flask**: Web framework for routing and request handling
- **SQLAlchemy**: ORM for database operations
- **Pandas**: Data processing for CSV/Excel files
- **SQLite**: Local database storage

### Frontend
- **Bootstrap 5**: Responsive UI framework
- **Chart.js**: Interactive data visualization
- **DataTables**: Enhanced table functionality

## Installation

1. Clone the repository
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run the application:
   ```
   python main.py
   ```
   or with Gunicorn:
   ```
   gunicorn --bind 0.0.0.0:5000 main:app
   ```

## Usage

1. Access the application at `http://localhost:5000`
2. Upload product data and SKU mappings
3. Import order data from marketplaces
4. View analytics on the dashboard

## Project Structure

- `app.py`: Flask application configuration
- `main.py`: Application entry point
- `models.py`: Database models
- `routes.py`: Application routes and views
- `data_processor.py`: File processing logic
- `sku_mapper.py`: SKU mapping functionality
- `static/`: Static assets (CSS, JS)
- `templates/`: HTML templates
- `uploads/`: Directory for uploaded files

## License

MIT
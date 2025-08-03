# Warehouse Management System (WMS)

## Overview

This is a comprehensive Warehouse Management System built with Flask and SQLAlchemy that processes marketplace sales data, manages product catalogs, and provides analytics dashboards. The system handles SKU mapping between different marketplaces (Amazon, Flipkart, etc.) and master SKUs, processes order data from CSV/Excel uploads, and provides a web interface for data visualization and management.

The application is designed to help businesses consolidate sales data from multiple marketplaces into a unified system with proper product mapping and analytics capabilities.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Framework
- **Flask**: Web framework providing RESTful routes and request handling
- **SQLAlchemy**: ORM for database operations with declarative base models
- **Werkzeug**: WSGI utilities including file upload handling and proxy fixing
- **Pandas**: Data processing for CSV/Excel file handling and transformation

### Database Design
- **SQLite**: Local database storage with connection pooling and health checks
- **Relational Schema**: Four main entities with foreign key relationships
  - `products`: Master product catalog with MSKUs as primary identifiers
  - `sku_mappings`: Marketplace-specific SKU to MSKU mappings with composite indexing
  - `orders`: Order headers with marketplace and customer information
  - `order_items`: Line items linking orders to products with quantities and pricing
- **Indexing Strategy**: Optimized indexes on frequently queried fields (MSKUs, order dates, marketplace SKUs)

### Data Processing Pipeline
- **SKU Mapping Tool**: Intelligent SKU resolution system that maps marketplace SKUs to master SKUs
- **File Processing**: Handles CSV and Excel uploads with validation and error logging
- **Data Transformation**: Cleans and normalizes data from different marketplace formats
- **Batch Processing**: Efficient bulk data insertion with transaction management

### Frontend Architecture
- **Jinja2 Templates**: Server-side rendering with template inheritance
- **Bootstrap 5**: Responsive UI framework with dark theme support
- **Chart.js**: Interactive data visualization for analytics dashboards
- **DataTables**: Enhanced table functionality with search, filtering, and pagination

### File Upload System
- **Secure File Handling**: Filename sanitization and file type validation
- **Size Limits**: 16MB maximum file size with proper error handling
- **Multiple Formats**: Support for CSV, Excel (.xlsx, .xls) file types
- **Processing Types**: Differentiated handling for orders, products, and mapping files

### Analytics Engine
- **Real-time Metrics**: Dashboard with key performance indicators
- **Time-based Analysis**: Configurable date ranges for trend analysis
- **Marketplace Segmentation**: Sales analysis by platform and geography
- **Product Performance**: Top-selling products and inventory insights

## External Dependencies

### Python Libraries
- **Flask**: Web application framework
- **Flask-SQLAlchemy**: Database ORM integration
- **Pandas**: Data manipulation and analysis
- **Werkzeug**: WSGI utilities and security helpers

### Frontend Libraries
- **Bootstrap 5**: CSS framework for responsive design
- **Chart.js**: JavaScript charting library for data visualization
- **DataTables**: jQuery plugin for enhanced table functionality
- **Font Awesome**: Icon library for UI elements

### Development Tools
- **SQLite**: Embedded database (can be migrated to PostgreSQL)
- **Python Logging**: Application logging and debugging
- **Gunicorn-compatible**: WSGI deployment ready with proxy fixing

### File Processing
- **Excel Support**: openpyxl/xlrd for Excel file reading
- **CSV Processing**: Native pandas CSV handling
- **File Validation**: MIME type checking and extension validation

### Security Features
- **Session Management**: Flask sessions with configurable secret keys
- **File Upload Security**: Secure filename handling and size restrictions
- **Proxy Headers**: Production-ready proxy header handling
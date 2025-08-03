/**
 * Dashboard JavaScript functionality for WMS
 * Handles chart initialization, data loading, and interactive features
 */

// Global chart instances
let salesTrendChart = null;
let marketplaceChart = null;
let stateChart = null;

// Chart.js default configuration
Chart.defaults.responsive = true;
Chart.defaults.maintainAspectRatio = false;
Chart.defaults.plugins.legend.display = true;

// Dark theme colors for charts
const chartColors = {
    primary: 'rgba(54, 162, 235, 0.8)',
    secondary: 'rgba(255, 99, 132, 0.8)',
    success: 'rgba(75, 192, 192, 0.8)',
    warning: 'rgba(255, 205, 86, 0.8)',
    info: 'rgba(153, 102, 255, 0.8)',
    danger: 'rgba(255, 99, 132, 0.8)',
    dark: 'rgba(108, 117, 125, 0.8)',
    light: 'rgba(248, 249, 250, 0.8)'
};

const chartBorderColors = {
    primary: 'rgba(54, 162, 235, 1)',
    secondary: 'rgba(255, 99, 132, 1)',
    success: 'rgba(75, 192, 192, 1)',
    warning: 'rgba(255, 205, 86, 1)',
    info: 'rgba(153, 102, 255, 1)',
    danger: 'rgba(255, 99, 132, 1)',
    dark: 'rgba(108, 117, 125, 1)',
    light: 'rgba(248, 249, 250, 1)'
};

/**
 * Initialize dashboard functionality
 */
document.addEventListener('DOMContentLoaded', function() {
    initializeCharts();
    initializeDataTables();
    initializeTooltips();
    initializeAutoRefresh();
});

/**
 * Initialize all charts on the dashboard
 */
function initializeCharts() {
    // Initialize sales trend chart if element exists
    const salesTrendCanvas = document.getElementById('salesTrendChart');
    if (salesTrendCanvas) {
        initializeSalesTrendChart();
    }
    
    // Initialize marketplace chart if element exists
    const marketplaceCanvas = document.getElementById('marketplaceChart');
    if (marketplaceCanvas) {
        initializeMarketplaceChart();
    }
    
    // Initialize state chart if element exists
    const stateCanvas = document.getElementById('stateChart');
    if (stateCanvas) {
        initializeStateChart();
    }
}

/**
 * Initialize sales trend chart with API data
 */
function initializeSalesTrendChart() {
    const ctx = document.getElementById('salesTrendChart').getContext('2d');
    const days = getSelectedTimeRange();
    
    fetch(`/api/dashboard/sales-chart?days=${days}`)
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                console.error('Error loading sales chart data:', data.error);
                showChartError('salesTrendChart', 'Error loading sales data');
                return;
            }
            
            if (salesTrendChart) {
                salesTrendChart.destroy();
            }
            
            salesTrendChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: data.labels || [],
                    datasets: [{
                        label: 'Orders',
                        data: data.orders || [],
                        borderColor: chartBorderColors.primary,
                        backgroundColor: chartColors.primary,
                        tension: 0.4,
                        fill: false,
                        yAxisID: 'y'
                    }, {
                        label: 'Revenue (₹)',
                        data: data.revenue || [],
                        borderColor: chartBorderColors.success,
                        backgroundColor: chartColors.success,
                        tension: 0.4,
                        fill: false,
                        yAxisID: 'y1'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    interaction: {
                        mode: 'index',
                        intersect: false,
                    },
                    scales: {
                        x: {
                            display: true,
                            title: {
                                display: true,
                                text: 'Date'
                            }
                        },
                        y: {
                            type: 'linear',
                            display: true,
                            position: 'left',
                            title: {
                                display: true,
                                text: 'Orders'
                            },
                            beginAtZero: true
                        },
                        y1: {
                            type: 'linear',
                            display: true,
                            position: 'right',
                            title: {
                                display: true,
                                text: 'Revenue (₹)'
                            },
                            beginAtZero: true,
                            grid: {
                                drawOnChartArea: false,
                            },
                        }
                    },
                    plugins: {
                        legend: {
                            position: 'top',
                        },
                        tooltip: {
                            callbacks: {
                                afterLabel: function(context) {
                                    if (context.datasetIndex === 1) {
                                        return 'Revenue: ₹' + context.parsed.y.toFixed(2);
                                    }
                                }
                            }
                        }
                    }
                }
            });
        })
        .catch(error => {
            console.error('Error fetching sales chart data:', error);
            showChartError('salesTrendChart', 'Failed to load sales data');
        });
}

/**
 * Initialize marketplace distribution chart
 */
function initializeMarketplaceChart() {
    const ctx = document.getElementById('marketplaceChart').getContext('2d');
    const days = getSelectedTimeRange();
    
    fetch(`/api/dashboard/marketplace-chart?days=${days}`)
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                console.error('Error loading marketplace chart data:', data.error);
                showChartError('marketplaceChart', 'Error loading marketplace data');
                return;
            }
            
            if (marketplaceChart) {
                marketplaceChart.destroy();
            }
            
            const colors = [
                chartColors.primary,
                chartColors.secondary,
                chartColors.success,
                chartColors.warning,
                chartColors.info,
                chartColors.danger
            ];
            
            marketplaceChart = new Chart(ctx, {
                type: 'doughnut',
                data: {
                    labels: data.labels || [],
                    datasets: [{
                        data: data.orders || [],
                        backgroundColor: colors.slice(0, data.labels?.length || 0),
                        borderColor: colors.slice(0, data.labels?.length || 0).map(color => color.replace('0.8', '1')),
                        borderWidth: 2
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'bottom',
                            labels: {
                                padding: 20,
                                usePointStyle: true
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    const label = context.label || '';
                                    const value = context.parsed || 0;
                                    const total = context.dataset.data.reduce((a, b) => a + b, 0);
                                    const percentage = ((value / total) * 100).toFixed(1);
                                    return `${label}: ${value} orders (${percentage}%)`;
                                }
                            }
                        }
                    }
                }
            });
        })
        .catch(error => {
            console.error('Error fetching marketplace chart data:', error);
            showChartError('marketplaceChart', 'Failed to load marketplace data');
        });
}

/**
 * Initialize state distribution chart
 */
function initializeStateChart() {
    // This would be implemented similar to marketplace chart
    // For now, leaving as placeholder since the data structure is similar
    const ctx = document.getElementById('stateChart').getContext('2d');
    
    // Placeholder implementation - would fetch from API in real scenario
    stateChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['Loading...'],
            datasets: [{
                label: 'Orders',
                data: [0],
                backgroundColor: chartColors.info,
                borderColor: chartBorderColors.info,
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Number of Orders'
                    }
                }
            }
        }
    });
}

/**
 * Initialize DataTables for enhanced table functionality
 */
function initializeDataTables() {
    // Initialize DataTables on tables with the data-table class
    const tables = document.querySelectorAll('table.data-table');
    tables.forEach(table => {
        if ($.fn.DataTable.isDataTable(table)) {
            $(table).DataTable().destroy();
        }
        
        $(table).DataTable({
            pageLength: 25,
            responsive: true,
            order: [],
            language: {
                search: "Search:",
                lengthMenu: "Show _MENU_ entries",
                info: "Showing _START_ to _END_ of _TOTAL_ entries",
                paginate: {
                    first: "First",
                    last: "Last",
                    next: "Next",
                    previous: "Previous"
                }
            },
            dom: '<"row"<"col-sm-12 col-md-6"l><"col-sm-12 col-md-6"f>>' +
                 '<"row"<"col-sm-12"tr>>' +
                 '<"row"<"col-sm-12 col-md-5"i><"col-sm-12 col-md-7"p>>'
        });
    });
}

/**
 * Initialize Bootstrap tooltips
 */
function initializeTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

/**
 * Initialize auto-refresh functionality for dashboard
 */
function initializeAutoRefresh() {
    // Auto-refresh dashboard every 5 minutes if on dashboard page
    if (window.location.pathname === '/dashboard' || window.location.pathname === '/') {
        setInterval(function() {
            refreshCharts();
        }, 300000); // 5 minutes
    }
}

/**
 * Refresh all charts with current data
 */
function refreshCharts() {
    if (salesTrendChart) {
        initializeSalesTrendChart();
    }
    if (marketplaceChart) {
        initializeMarketplaceChart();
    }
    if (stateChart) {
        initializeStateChart();
    }
}

/**
 * Get selected time range from UI controls
 */
function getSelectedTimeRange() {
    const selectedRange = document.querySelector('input[name="timeRange"]:checked');
    return selectedRange ? selectedRange.value : '30';
}

/**
 * Show error message in chart container
 */
function showChartError(canvasId, message) {
    const canvas = document.getElementById(canvasId);
    if (canvas) {
        const container = canvas.parentElement;
        container.innerHTML = `
            <div class="d-flex align-items-center justify-content-center h-100 text-muted">
                <div class="text-center">
                    <i class="fas fa-exclamation-triangle fa-2x mb-2"></i>
                    <p class="mb-0">${message}</p>
                    <button class="btn btn-sm btn-outline-primary mt-2" onclick="refreshCharts()">
                        <i class="fas fa-refresh me-1"></i>Retry
                    </button>
                </div>
            </div>
        `;
    }
}

/**
 * Show loading state in chart container
 */
function showChartLoading(canvasId) {
    const canvas = document.getElementById(canvasId);
    if (canvas) {
        const container = canvas.parentElement;
        container.innerHTML = `
            <div class="d-flex align-items-center justify-content-center h-100">
                <div class="text-center">
                    <div class="spinner-border text-primary mb-2" role="status">
                        <span class="visually-hidden">Loading...</span>
                    </div>
                    <p class="text-muted mb-0">Loading chart data...</p>
                </div>
            </div>
        `;
    }
}

/**
 * Format numbers for display
 */
function formatNumber(num) {
    if (num >= 1000000) {
        return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
        return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
}

/**
 * Format currency for display
 */
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(amount);
}

/**
 * Show notification toast
 */
function showNotification(message, type = 'info') {
    const toastContainer = document.getElementById('toast-container') || createToastContainer();
    
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.setAttribute('role', 'alert');
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">
                ${message}
            </div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    
    toastContainer.appendChild(toast);
    
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
    
    // Remove toast element after it's hidden
    toast.addEventListener('hidden.bs.toast', function() {
        toast.remove();
    });
}

/**
 * Create toast container if it doesn't exist
 */
function createToastContainer() {
    const container = document.createElement('div');
    container.id = 'toast-container';
    container.className = 'toast-container position-fixed top-0 end-0 p-3';
    container.style.zIndex = 9999;
    document.body.appendChild(container);
    return container;
}

/**
 * Handle file upload progress
 */
function handleFileUploadProgress(event) {
    if (event.lengthComputable) {
        const percentComplete = (event.loaded / event.total) * 100;
        updateProgressBar(percentComplete);
    }
}

/**
 * Update progress bar
 */
function updateProgressBar(percent) {
    const progressBar = document.querySelector('.upload-progress .progress-bar');
    if (progressBar) {
        progressBar.style.width = percent + '%';
        progressBar.setAttribute('aria-valuenow', percent);
        progressBar.textContent = Math.round(percent) + '%';
    }
}

/**
 * Export functionality for tables
 */
function exportTableToCSV(tableId, filename) {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const csv = [];
    const rows = table.querySelectorAll('tr');
    
    for (let i = 0; i < rows.length; i++) {
        const row = [];
        const cols = rows[i].querySelectorAll('td, th');
        
        for (let j = 0; j < cols.length; j++) {
            let text = cols[j].innerText;
            // Escape quotes and wrap in quotes if contains comma
            if (text.includes(',') || text.includes('"')) {
                text = '"' + text.replace(/"/g, '""') + '"';
            }
            row.push(text);
        }
        
        csv.push(row.join(','));
    }
    
    // Download CSV
    const csvContent = csv.join('\n');
    const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
    const link = document.createElement('a');
    const url = URL.createObjectURL(blob);
    
    link.setAttribute('href', url);
    link.setAttribute('download', filename + '.csv');
    link.style.visibility = 'hidden';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

/**
 * Debounce function for search inputs
 */
function debounce(func, wait, immediate) {
    let timeout;
    return function executedFunction() {
        const context = this;
        const args = arguments;
        const later = function() {
            timeout = null;
            if (!immediate) func.apply(context, args);
        };
        const callNow = immediate && !timeout;
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
        if (callNow) func.apply(context, args);
    };
}

// Global utility functions
window.WMS = {
    refreshCharts,
    showNotification,
    formatNumber,
    formatCurrency,
    exportTableToCSV,
    debounce
};

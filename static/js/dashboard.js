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
 * Get the selected time range from the dashboard buttons
 */
function getSelectedDays() {
    const activeButton = document.querySelector('.btn-days.active');
    if (activeButton) {
        return activeButton.getAttribute('data-days') || 30;
    }
    return 30; // Default to 30 days
}

/**
 * Show loading spinner for a specific chart
 * @param {string} chartId - The ID of the chart canvas element
 */
function showLoadingSpinner(chartId) {
    // If no specific chart ID is provided, try to use the global spinner
    if (!chartId) {
        const spinner = document.getElementById('chartLoadingSpinner');
        if (spinner) {
            spinner.classList.remove('d-none');
            return;
        }
    }
    
    // Find the chart's container and show its spinner
    const canvas = document.getElementById(chartId);
    if (canvas) {
        const container = canvas.closest('.card-body');
        if (container) {
            const spinner = container.querySelector('.chart-loading-spinner');
            if (spinner) {
                spinner.classList.remove('d-none');
            }
        }
    }
}

/**
 * Hide loading spinner for a specific chart
 * @param {string} chartId - The ID of the chart canvas element
 */
function hideLoadingSpinner(chartId) {
    // If no specific chart ID is provided, try to use the global spinner
    if (!chartId) {
        const spinner = document.getElementById('chartLoadingSpinner');
        if (spinner) {
            spinner.classList.add('d-none');
            return;
        }
    }
    
    // Find the chart's container and hide its spinner
    const canvas = document.getElementById(chartId);
    if (canvas) {
        const container = canvas.closest('.card-body');
        if (container) {
            const spinner = container.querySelector('.chart-loading-spinner');
            if (spinner) {
                spinner.classList.add('d-none');
            }
        }
    }
}

/**
 * Show error message when data fetching fails
 */
function showErrorMessage(message) {
    const errorContainer = document.getElementById('chartErrorContainer');
    if (errorContainer) {
        errorContainer.textContent = message;
        errorContainer.classList.remove('d-none');
        setTimeout(() => {
            errorContainer.classList.add('d-none');
        }, 5000);
    }
}

/**
 * Format currency values for display
 */
function formatCurrency(value) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 2
    }).format(value);
}

/**
 * Initialize sales trend chart with data from window.dashboardData
 */
function initializeSalesTrendChart() {
    const chartId = 'salesTrendChart';
    const ctx = document.getElementById(chartId);
    if (!ctx) return;
    
    showLoadingSpinner(chartId);
    
    try {
        // Check if we have data from the template
        if (window.dashboardData && window.dashboardData.dailySales && window.dashboardData.dailySales.length > 0) {
            const dailySales = window.dashboardData.dailySales;
            
            if (salesTrendChart) {
                salesTrendChart.destroy();
            }
            
            // Format data for Chart.js
            const labels = dailySales.map(item => item[0]);
            const orders = dailySales.map(item => item[1]);
            const revenue = dailySales.map(item => item[2] || 0);
            
            salesTrendChart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Orders',
                        data: orders,
                        borderColor: chartBorderColors.primary,
                        backgroundColor: chartColors.primary,
                        tension: 0.4,
                        fill: false,
                        yAxisID: 'y'
                    }, {
                        label: 'Revenue (₹)',
                        data: revenue,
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
            hideLoadingSpinner(chartId);
        } else {
            hideLoadingSpinner(chartId);
            showErrorMessage('No sales data available');
        }
    } catch (error) {
        console.error('Error initializing sales trend chart:', error);
        hideLoadingSpinner(chartId);
        showErrorMessage('Failed to load sales data');
    }
}

/**
 * Initialize marketplace distribution chart with data from window.dashboardData
 */
function initializeMarketplaceChart() {
    const chartId = 'marketplaceChart';
    const ctx = document.getElementById(chartId);
    if (!ctx) return;
    
    showLoadingSpinner(chartId);
    
    try {
        // Check if we have data from the template
        if (window.dashboardData && window.dashboardData.marketplaceData && window.dashboardData.marketplaceData.length > 0) {
            const marketplaceData = window.dashboardData.marketplaceData;
            
            if (marketplaceChart) {
                marketplaceChart.destroy();
            }
            
            // Format data for Chart.js
            const labels = marketplaceData.map(item => item[0]);
            const orders = marketplaceData.map(item => item[1]);
            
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
                    labels: labels,
                    datasets: [{
                        data: orders,
                        backgroundColor: colors.slice(0, labels.length),
                        borderColor: colors.slice(0, labels.length).map(color => color.replace('0.8', '1')),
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
            hideLoadingSpinner(chartId);
        } else {
            hideLoadingSpinner(chartId);
            showErrorMessage('No marketplace data available');
        }
    } catch (error) {
        console.error('Error initializing marketplace chart:', error);
        hideLoadingSpinner(chartId);
        showErrorMessage('Failed to load marketplace data');
    }
}

/**
 * Initialize state distribution chart with data from window.dashboardData
 */
function initializeStateChart() {
    const chartId = 'stateChart';
    const ctx = document.getElementById(chartId);
    if (!ctx) return;
    
    showLoadingSpinner(chartId);
    
    try {
        // Check if we have data from the template
        if (window.dashboardData && window.dashboardData.stateData && window.dashboardData.stateData.length > 0) {
            const stateData = window.dashboardData.stateData;
            
            if (stateChart) {
                stateChart.destroy();
            }
            
            // Format data for Chart.js
            const labels = stateData.map(item => item[0]);
            const orders = stateData.map(item => item[1]);
            const revenue = stateData.map(item => item[2] || 0);
            
            stateChart = new Chart(ctx.getContext('2d'), {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: 'Orders',
                        data: orders,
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
                        },
                        tooltip: {
                            callbacks: {
                                label: function(context) {
                                    const index = context.dataIndex;
                                    const orderCount = orders[index];
                                    const revenueValue = formatCurrency(revenue[index]);
                                    return [`Orders: ${orderCount}`, `Revenue: ${revenueValue}`];
                                }
                            }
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
            hideLoadingSpinner(chartId);
        } else {
            hideLoadingSpinner(chartId);
            showErrorMessage('No state data available');
        }
    } catch (error) {
        console.error('Error initializing state chart:', error);
        hideLoadingSpinner(chartId);
        showErrorMessage('Failed to load state chart data');
    }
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
 * Refresh all charts with current data
 * Note: This function now relies on window.dashboardData being updated
 * when the page is refreshed or when time range changes
 */
function refreshCharts() {
    // Since we're now using data from the template, we need to reload the page
    // to get fresh data when the time range changes
    if (window.dashboardData && window.dashboardData.selectedDays) {
        const currentSelectedDays = getSelectedDays();
        if (currentSelectedDays !== window.dashboardData.selectedDays) {
            // Reload the page with the new days parameter
            window.location.href = `/dashboard?days=${currentSelectedDays}`;
            return;
        }
    }
    
    // Otherwise just reinitialize the charts with existing data
    initializeSalesTrendChart();
    initializeMarketplaceChart();
    initializeStateChart();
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

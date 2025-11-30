// Task Analyzer JavaScript
let tasks = [];
const API_BASE_URL = 'http://127.0.0.1:8000';

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

function initializeApp() {
    // Setup form submission
    const taskForm = document.getElementById('taskForm');
    taskForm.addEventListener('submit', handleFormSubmit);

    // Setup analyze button
    const analyzeBtn = document.getElementById('analyzeBtn');
    analyzeBtn.addEventListener('click', handleAnalyze);

    // Setup strategy description updates
    const strategySelect = document.getElementById('strategy');
    strategySelect.addEventListener('change', updateStrategyDescription);

    // Initialize strategy description
    updateStrategyDescription();

    // Show task counter if tasks exist
    updateTaskCounter();
}

// Handle form submission
function handleFormSubmit(e) {
    e.preventDefault();

    const title = document.getElementById('title').value.trim();
    const due_date = document.getElementById('due_date').value;
    const estimated_hours = parseFloat(document.getElementById('estimated_hours').value);
    const importance = parseInt(document.getElementById('importance').value);
    const deps = document.getElementById('dependencies').value.trim();

    // Validation
    if (!title || !due_date || !estimated_hours || !importance) {
        showError('Please fill in all required fields');
        return;
    }

    if (importance < 1 || importance > 10) {
        showError('Importance must be between 1 and 10');
        return;
    }

    let dependencies = [];
    if (deps) {
        dependencies = deps.split(',').map(x => x.trim()).filter(x => x.length > 0);
    }

    const task = {
        title,
        due_date,
        estimated_hours,
        importance,
        dependencies
    };

    tasks.push(task);
    
    // Show success feedback
    showSuccessFeedback();
    
    // Reset form
    taskForm.reset();
    
    // Update task counter
    updateTaskCounter();
}

// Show success feedback
function showSuccessFeedback() {
    const btn = document.querySelector('#taskForm button[type="submit"]');
    const originalText = btn.innerHTML;
    
    btn.innerHTML = '<span class="btn-icon">✅</span> Task Added!';
    btn.style.background = 'linear-gradient(135deg, #10b981 0%, #059669 100%)';
    
    setTimeout(() => {
        btn.innerHTML = originalText;
        btn.style.background = '';
    }, 2000);
}

// Update task counter
function updateTaskCounter() {
    const counter = document.getElementById('taskCounter');
    const count = document.getElementById('taskCount');
    
    if (tasks.length > 0) {
        count.textContent = tasks.length;
        counter.classList.remove('hidden');
    } else {
        counter.classList.add('hidden');
    }
}

// Update strategy description
function updateStrategyDescription() {
    const strategy = document.getElementById('strategy').value;
    const description = document.getElementById('strategyDescription');
    
    const descriptions = {
        'smart_balance': 'Balances importance, deadlines, and effort for optimal task ordering',
        'fastest': 'Prioritizes quick wins - tasks that can be completed quickly',
        'high_impact': 'Focuses on high-importance tasks regardless of effort',
        'deadline': 'Prioritizes tasks based on approaching deadlines'
    };
    
    description.textContent = descriptions[strategy] || descriptions['smart_balance'];
}

// Handle analyze button click
async function handleAnalyze() {
    // Hide previous results and errors
    hideResults();
    hideError();
    hideLoading();

    // Get payload
    let payload = [];
    const jsonText = document.getElementById('jsonInput').value.trim();

    if (jsonText) {
        try {
            payload = JSON.parse(jsonText);
            if (!Array.isArray(payload)) {
                throw new Error('JSON must be an array');
            }
        } catch (e) {
            showError(`Invalid JSON: ${e.message}`);
            return;
        }
    } else if (tasks.length === 0) {
        showError('Please add tasks or paste a JSON array of tasks');
        return;
    } else {
        payload = tasks;
    }

    // Validate payload
    if (payload.length === 0) {
        showError('No tasks to analyze');
        return;
    }

    // Validate task structure
    for (let i = 0; i < payload.length; i++) {
        const task = payload[i];
        if (!task.title || !task.due_date || task.estimated_hours === undefined || task.importance === undefined) {
            showError(`Task ${i + 1} is missing required fields (title, due_date, estimated_hours, importance)`);
            return;
        }
    }

    const strategy = document.getElementById('strategy').value;
    const body = {
        strategy: strategy,
        tasks: payload
    };

    // Show loading state
    showLoading();

    try {
        const response = await fetch(`${API_BASE_URL}/api/tasks/analyze/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(body),
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || errorData.message || `HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        
        if (data.results && Array.isArray(data.results)) {
            displayResults(data.results);
        } else {
            throw new Error('Invalid response format from server');
        }
    } catch (error) {
        console.error('Error analyzing tasks:', error);
        
        if (error.message.includes('Failed to fetch') || error.message.includes('NetworkError')) {
            showError('Unable to connect to the server. Please make sure the Django backend is running on http://127.0.0.1:8000');
        } else {
            showError(`Error: ${error.message}`);
        }
    } finally {
        hideLoading();
    }
}

// Display results
function displayResults(results) {
    const resultsSection = document.getElementById('results');
    const resultsContainer = document.getElementById('resultsContainer');
    const resultsCount = document.getElementById('resultsCount');
    
    // Clear previous results
    resultsContainer.innerHTML = '';
    
    // Show results section
    resultsSection.classList.remove('hidden');
    
    // Update count
    resultsCount.textContent = `${results.length} task${results.length !== 1 ? 's' : ''} analyzed`;
    
    // Sort results by score (highest first)
    const sortedResults = [...results].sort((a, b) => (b.score || 0) - (a.score || 0));
    
    // Display each task
    sortedResults.forEach((task, index) => {
        const taskCard = createTaskCard(task, index);
        resultsContainer.appendChild(taskCard);
    });
    
    // Scroll to results
    resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Create task card element
function createTaskCard(task, index) {
    const taskDiv = document.createElement('div');
    
    // Determine priority class based on score
    let priorityClass = 'low';
    if (task.score >= 70) {
        priorityClass = 'high';
    } else if (task.score >= 40) {
        priorityClass = 'medium';
    }
    
    taskDiv.className = `task ${priorityClass}`;
    
    // Format date
    const dueDate = new Date(task.due_date);
    const formattedDate = dueDate.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric'
    });
    
    // Format dependencies
    const depsText = task.dependencies && task.dependencies.length > 0
        ? task.dependencies.join(', ')
        : 'None';
    
    taskDiv.innerHTML = `
        <div class="task-header">
            <h3 class="task-title">${escapeHtml(task.title)}</h3>
            <div class="task-score">${Math.round(task.score || 0)}</div>
        </div>
        <div class="task-details">
            <div class="task-detail">
                <span class="task-detail-label">Due Date</span>
                <span class="task-detail-value">${formattedDate}</span>
            </div>
            <div class="task-detail">
                <span class="task-detail-label">Importance</span>
                <span class="task-detail-value">${task.importance}/10</span>
            </div>
            <div class="task-detail">
                <span class="task-detail-label">Estimated Hours</span>
                <span class="task-detail-value">${task.estimated_hours} hrs</span>
            </div>
            <div class="task-detail">
                <span class="task-detail-label">Dependencies</span>
                <span class="task-detail-value">${escapeHtml(depsText)}</span>
            </div>
        </div>
        ${task.reason ? `
            <div class="task-reason">
                <div class="task-reason-label">Priority Reason</div>
                <div class="task-reason-text">${escapeHtml(task.reason)}</div>
            </div>
        ` : ''}
        ${task.explanation ? `
            <div class="task-explanation">
                <div class="task-explanation-label">Explanation</div>
                <div>${escapeHtml(task.explanation)}</div>
            </div>
        ` : ''}
    `;
    
    // Add animation delay
    taskDiv.style.animationDelay = `${index * 0.1}s`;
    
    return taskDiv;
}

// Show loading state
function showLoading() {
    const loadingState = document.getElementById('loadingState');
    loadingState.classList.remove('hidden');
}

// Hide loading state
function hideLoading() {
    const loadingState = document.getElementById('loadingState');
    loadingState.classList.add('hidden');
}

// Show error
function showError(message) {
    const errorState = document.getElementById('errorState');
    const errorMessage = document.getElementById('errorMessage');
    
    errorMessage.textContent = message;
    errorState.classList.remove('hidden');
    
    // Scroll to error
    errorState.scrollIntoView({ behavior: 'smooth', block: 'center' });
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        hideError();
    }, 5000);
}

// Hide error
function hideError() {
    const errorState = document.getElementById('errorState');
    errorState.classList.add('hidden');
}

// Hide results
function hideResults() {
    const resultsSection = document.getElementById('results');
    resultsSection.classList.add('hidden');
}

// Utility function to escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

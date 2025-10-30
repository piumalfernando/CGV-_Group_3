document.addEventListener('DOMContentLoaded', () => {
    const uploadForm = document.getElementById('uploadForm');
    if (uploadForm) {
        uploadForm.addEventListener('submit', handleFormSubmit);
    }
});

async function handleFormSubmit(e) {
    e.preventDefault();

    const fileInput = document.getElementById('file-upload');
    const file = fileInput.files[0];
    const statusMessage = document.getElementById('statusMessage');
    const processBtn = document.getElementById('processBtn');

    // Validate input
    if (!file) {
        showStatus('Please select an image file first', 'error');
        return;
    }

    // Check file type
    const validTypes = ['image/jpeg', 'image/png', 'image/bmp', 'image/tiff'];
    if (!validTypes.includes(file.type)) {
        showStatus('Invalid file type. Please upload a JPEG, PNG, BMP, or TIFF image.', 'error');
        return;
    }

    // Check file size (limit to 5MB)
    if (file.size > 5 * 1024 * 1024) {
        showStatus('File too large. Please upload an image smaller than 5MB.', 'error');
        return;
    }

    // Update UI
    processBtn.disabled = true;
    processBtn.textContent = 'Processing...';
    showStatus('Processing your receipt...', 'info');

    try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await fetch('/process', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`Server error: ${response.status}`);
        }

        // Reload the page to show results (since we're using Flask template rendering)
        window.location.reload();

    } catch (error) {
        console.error('Processing error:', error);
        showStatus(`Error: ${error.message}`, 'error');
    } finally {
        processBtn.disabled = false;
        processBtn.textContent = 'Upload & Process';
    }
}

function showStatus(message, type) {
    const statusMessage = document.getElementById('statusMessage');
    if (!statusMessage) return;

    statusMessage.textContent = message;
    statusMessage.className = 'status-message'; // Reset classes
    statusMessage.classList.add(`status-${type}`);
    statusMessage.style.display = 'block';

    // Auto-hide success messages after 5 seconds
    if (type === 'success') {
        setTimeout(() => {
            statusMessage.style.display = 'none';
        }, 5000);
    }
}
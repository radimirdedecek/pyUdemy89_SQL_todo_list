// // 1. Handle Checkboxes
document.querySelector('.board').addEventListener('click', function(event) {
    if (event.target.classList.contains('check_task')) {
        const taskId = event.target.getAttribute('data-task-id');
        console.log("Checkbox clicked for task:", taskId); // Check VS Code terminal for this!

        fetch(`/check_task/${taskId}`)
            .then(response => response.json())
            .then(data => {
                console.log("Server updated state to:", data.new_state);
            });
    }
    if (event.target.classList.contains('task-text')) {
        const span = event.target;
        const taskId = span.closest('.task-card').getAttribute('data-id');
        
        // We use a data attribute to store the "full" text so we don't lose line breaks
        const fullText = span.getAttribute('data-full-text') || span.innerText;

        const textarea = document.createElement('textarea');
        textarea.value = fullText;
        textarea.className = 'edit-textarea';

        span.replaceWith(textarea);
        textarea.focus();

        const saveChange = () => {
            const newText = textarea.value;
            if (newText && newText !== fullText) {
                fetch(`/update_task_text/${taskId}`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                    body: `text=${encodeURIComponent(newText)}`
                });
                // span.innerText = newText; // CSS will handle the truncation
                const firstLine = newText.split('\n')[0];
                span.innerText = firstLine; 
                span.setAttribute('data-full-text', newText); // Save full text here
            }
            textarea.replaceWith(span);
        };

        // Note: For textareas, 'Enter' usually creates a new line.
        // Users should click away (blur) or we can add a 'Save' button.
        textarea.addEventListener('blur', saveChange);
        
        // If they hit Cmd+Enter or Ctrl+Enter, save it
        textarea.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                saveChange();
            }
        });
    }
    if (event.target.classList.contains('list-name')) {
        const h3 = event.target;
        const listId = h3.getAttribute('data-list-id');
        const currentName = h3.innerText;

        // 1. Create input
        const input = document.createElement('input');
        input.type = 'text';
        input.value = currentName;
        input.className = 'edit-list-input'; // We will style this below

        // 2. Swap H3 for Input
        h3.replaceWith(input);
        input.focus();

        const saveListName = () => {
            const newName = input.value;
            if (newName && newName !== currentName) {
                fetch(`/rename-list/${listId}`, {
                    method: 'POST',
                    headers: {'Content-Type': 'application/x-www-form-urlencoded'},
                    body: `name=${encodeURIComponent(newName)}`
                });
                h3.innerText = newName;
            }
            input.replaceWith(h3);
        };

        // 3. Save on Enter or Blur
        input.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') saveListName();
            if (e.key === 'Escape') { input.value = currentName; saveListName(); }
        });
        input.addEventListener('blur', saveListName);
    }
});

// 2. Move Tasks - SortableJS code
document.querySelectorAll('.task-container').forEach(container => {
    new Sortable(container, {
        group: 'kanban',
        handle: '.handle',
        animation: 150,
        forceFallback: true,
        onEnd: function (evt) {
            // Get the task ID from the data-id attribute we added in HTML
            const taskId = evt.item.getAttribute('data-id');
            const newIndex = evt.newIndex;
            const newListId = evt.to.id.replace('list-', '');
            // Send the new position to the server
            fetch(`/move_task/${taskId}?new_index=${newIndex}&new_list_id=${newListId}`)
                .then(response => response.json())
                .then(data => {
                    console.log("Database updated successfully");
                });
        }
    });
});
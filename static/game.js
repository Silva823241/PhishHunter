// static/game.js

document.addEventListener("DOMContentLoaded", function() {
    // Select all mission action buttons
    const missionBtns = document.querySelectorAll('.btn-action');

    missionBtns.forEach(btn => {
        btn.addEventListener('click', function(event) {
            //1: Prevent the default form submission first
            event.preventDefault(); 

            //2: Add 'is-clicked' class to trigger CSS animation
            this.classList.add('is-clicked');

            //Find the closest form for this button
            const form = this.closest('form');

            //3: Create a hidden input to pass 'phish' or 'legit' value
            const hiddenInput = document.createElement('input');
            hiddenInput.type = 'hidden';
            hiddenInput.name = 'player_choice';
            hiddenInput.value = this.value; 
            form.appendChild(hiddenInput);

            //4: Wait 500ms for the animation to finish, then submit the form
            setTimeout(() => {
                form.submit();
            }, 500); 
        });
    });
});
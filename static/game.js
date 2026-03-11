// static/game.js

document.addEventListener("DOMContentLoaded", function() {
    // 选中所有的提交按钮
    const missionBtns = document.querySelectorAll('.mission-btn');

    missionBtns.forEach(btn => {
        btn.addEventListener('click', function(event) {
            // 1. 阻止表单立刻跳转的默认行为
            event.preventDefault(); 

            // 2. 给被点击的按钮加上 'is-clicked' 类，触发 CSS 变形动画
            this.classList.add('is-clicked');

            // 获取当前的表单
            const form = this.closest('form');

            // 3. 动态创建一个隐藏的输入框，传递 'phish' 或 'legit'
            const hiddenInput = document.createElement('input');
            hiddenInput.type = 'hidden';
            hiddenInput.name = 'player_choice';
            hiddenInput.value = this.value; 
            form.appendChild(hiddenInput);

            // 4. 等待 500 毫秒 (让动画播完)，然后提交表单
            setTimeout(() => {
                form.submit();
            }, 500); 
        });
    });
});
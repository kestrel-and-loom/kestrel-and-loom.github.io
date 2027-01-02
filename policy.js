// Start collapsed on small screens. Respect manual changes until the layout switches.
const narrow = matchMedia('(max-width: 820px)');
const contents = document.querySelector('.contents');
function setContentsLayout() {
  contents.open = !narrow.matches;
}
setContentsLayout();
narrow.addEventListener('change', setContentsLayout);

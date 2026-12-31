function filterHowTo(value) {
  const input = document.getElementById('guide-search');
  input.value = value;
  const query = value.trim().toLowerCase();
  const cards = [...document.querySelectorAll('#pg-how-to-use .guide-searchable')];
  let count = 0;
  cards.forEach(card => {
    card.hidden = !!query && !card.textContent.toLowerCase().includes(query);
    if (!card.hidden) { count++; if (query) card.open = true; }
  });
  document.getElementById('guide-results').textContent = query ? `${count} matching sections` : 'Browse the guide or search for a feature or error.';
  if(query && count===0) document.getElementById('guide-results').textContent='No matching sections. Try a feature name such as inventory or clear the search.';
}
function toggleHowTo(expand) {
  document.querySelectorAll('#pg-how-to-use .guide-searchable').forEach(card => { if (!card.hidden) card.open = expand; });
}
function updateGuideChecklist() {
  const boxes = [...document.querySelectorAll('#pg-how-to-use .guide-checklist input')];
  document.getElementById('guide-progress').textContent = `${boxes.filter(box => box.checked).length} of ${boxes.length} complete. This is your manual checklist, not a connection test.`;
}
async function copyGuideValue(button) {
  try {
    await navigator.clipboard.writeText(button.dataset.copy);
    document.getElementById('guide-copy-status').textContent = 'Copied to clipboard.';
  } catch (_) {
    document.getElementById('guide-copy-status').textContent = 'Clipboard is unavailable. Select and copy the displayed text manually.';
  }
}
function enlargeGuideImage(button) {
  const source = button.querySelector('img');
  const dialog = document.getElementById('guide-image-dialog');
  // Use the same image-only popup for every step, including split layouts.
  dialog.classList.remove('guide-full-step');
  dialog.querySelectorAll('.guide-expanded-copy').forEach(node=>node.remove());
  dialog.querySelector('img').src = source.src;
  dialog.querySelector('img').alt = source.alt;
  dialog.showModal();
}

function jumpToTutorial(id){
  filterHowTo('');
  const tutorial=document.getElementById('tutorial-'+id);
  if(!tutorial)return;
  tutorial.open=true;
  document.querySelectorAll('#pg-how-to-use .guide-nav a').forEach(link=>{
    if(link.getAttribute('href')==='#tutorial-'+id)link.setAttribute('aria-current','location');
    else link.removeAttribute('aria-current');
  });
  tutorial.scrollIntoView({behavior:'smooth',block:'start'});
  tutorial.querySelector('summary').focus({preventScroll:true});
}

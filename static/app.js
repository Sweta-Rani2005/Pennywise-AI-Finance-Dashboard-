// Small UX helpers. The dashboard works without JavaScript; this only improves interactions.
document.addEventListener('DOMContentLoaded', () => {
  const kind = document.getElementById('kind');
  const category = document.querySelector('select[name="category"]');
  if (kind && category) {
    const updateCategory = () => {
      category.disabled = kind.value === 'income';
      category.style.opacity = category.disabled ? '.45' : '1';
    };
    kind.addEventListener('change', updateCategory);
    updateCategory();
  }
});

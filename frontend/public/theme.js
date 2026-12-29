// Runs before the first paint. The app is light unless dark mode was chosen in the account menu.
try {
  document.documentElement.classList.toggle('dark', localStorage.getItem('theme') === 'dark')
} catch {}

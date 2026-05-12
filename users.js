// Default users (seeded once)
const DEFAULT_USERS = [
  { username: 'admin', password: 'admin123', name: 'Administrator' }
];

function getUsers() {
  const stored = localStorage.getItem('ppcat_users');
  if (!stored) {
    localStorage.setItem('ppcat_users', JSON.stringify(DEFAULT_USERS));
    return DEFAULT_USERS;
  }
  return JSON.parse(stored);
}

function saveUsers(users) {
  localStorage.setItem('ppcat_users', JSON.stringify(users));
}

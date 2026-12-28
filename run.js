const { spawn } = require('child_process');
const fs = require('fs');

const candidates = [
  'G:\\Anaconda3\\python.exe',
  'C:\\ProgramData\\Anaconda3\\python.exe',
  'C:\\Users\\dell\\anaconda3\\python.exe',
  process.env.PYTHON,
  'python',
  'py'
].filter(Boolean);

let pythonPath = 'python';
for (const cand of candidates) {
  if (fs.existsSync(cand)) {
    pythonPath = cand;
    break;
  }
}

const arg = process.argv[2] || 'start';

let cmdArgs = [];
if (arg === 'test') {
  cmdArgs = ['-m', 'pytest', 'backend/tests/test_backend.py'];
} else if (arg === 'preview') {
  cmdArgs = ['-m', 'http.server', '8080'];
} else {
  cmdArgs = ['backend/run.py'];
}

const proc = spawn(pythonPath, cmdArgs, { stdio: 'inherit' });
proc.on('exit', (code) => {
  process.exit(code || 0);
});
proc.on('error', (err) => {
  console.error('Failed to start process:', err);
  process.exit(1);
});

import { existsSync, readdirSync, rmSync } from 'node:fs';
import path from 'node:path';

const root = process.cwd();

function safeRemove(targetPath) {
  try {
    rmSync(targetPath, { recursive: true, force: true });
    console.log(`[prepare-dev] Removed ${path.basename(targetPath)}`);
  } catch (error) {
    console.warn(`[prepare-dev] Could not remove ${targetPath}: ${error.message}`);
  }
}

const nextDir = path.join(root, '.next');
if (existsSync(nextDir)) {
  safeRemove(nextDir);
}

const entries = readdirSync(root, { withFileTypes: true });
for (const entry of entries) {
  if (!entry.isDirectory()) continue;
  if (!entry.name.startsWith('.next_broken_')) continue;
  safeRemove(path.join(root, entry.name));
}

console.log('[prepare-dev] Next.js cache prepared.');

#!/usr/bin/env node
'use strict';

/**
 * architect-loop installer.
 *
 * Copies this skill package into ~/.claude/skills/architect-loop (or a
 * directory given via --target). Pure Node stdlib (fs, path, os) — no
 * dependencies, no network calls, no telemetry.
 *
 * Usage:
 *   npx github:masood-ahmed-k/architect-loop
 *   node scripts/install.js                  (from a local clone)
 *   node scripts/install.js --target <dir>   (install somewhere else, e.g. for testing)
 */

const fs = require('fs');
const path = require('path');
const os = require('os');

const SKILL_NAME = 'architect-loop';

// Resolved relative to this file so it works both from a local clone and
// from an npx-extracted GitHub tarball, regardless of the current working
// directory the installer is invoked from.
const PACKAGE_ROOT = path.resolve(__dirname, '..');

// What actually belongs in an installed skill directory. Deliberately
// excludes package.json / scripts/install.js / node_modules / .git — those
// are packaging artifacts, not skill content.
const ITEMS_TO_COPY = [
  'SKILL.md',
  'references',
  path.join('scripts', 'quiet.py'),
  'README.md',
  'LICENSE',
];

function parseArgs(argv) {
  const args = { target: null };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--target' || arg === '-t') {
      args.target = argv[i + 1];
      i++;
    } else if (arg.startsWith('--target=')) {
      args.target = arg.slice('--target='.length);
    } else if (arg === '--help' || arg === '-h') {
      args.help = true;
    }
  }
  return args;
}

function printHelp() {
  console.log([
    'architect-loop installer',
    '',
    'Usage:',
    '  npx github:masood-ahmed-k/architect-loop [--target <dir>]',
    '',
    'Options:',
    '  --target <dir>   Install into <dir> instead of ~/.claude/skills/architect-loop',
    '  -h, --help        Show this help',
  ].join('\n'));
}

function copyRecursive(src, dest) {
  const stat = fs.statSync(src);
  if (stat.isDirectory()) {
    fs.mkdirSync(dest, { recursive: true });
    for (const entry of fs.readdirSync(src)) {
      copyRecursive(path.join(src, entry), path.join(dest, entry));
    }
  } else {
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    fs.copyFileSync(src, dest);
  }
}

function resolveTargetBase(explicitTarget) {
  if (explicitTarget) {
    return path.resolve(explicitTarget);
  }

  let home;
  try {
    home = os.homedir();
  } catch (err) {
    home = null;
  }

  if (!home || typeof home !== 'string' || home.length === 0) {
    console.error('error: could not resolve a home directory (os.homedir() failed or returned empty).');
    console.error('Install to a specific location instead: npx github:masood-ahmed-k/architect-loop --target <dir>');
    process.exit(1);
  }

  return path.join(home, '.claude', 'skills', SKILL_NAME);
}

function main() {
  const args = parseArgs(process.argv.slice(2));

  if (args.help) {
    printHelp();
    return;
  }

  const targetBase = resolveTargetBase(args.target);
  const alreadyExists = fs.existsSync(targetBase);

  if (alreadyExists) {
    console.log(`updating existing install at ${targetBase}`);
  }

  try {
    fs.mkdirSync(targetBase, { recursive: true });
  } catch (err) {
    console.error(`error: could not create install directory: ${targetBase}`);
    console.error(`  ${err.message}`);
    console.error('Check that the destination is writable, or pass --target <dir> to install elsewhere.');
    process.exit(1);
  }

  try {
    for (const item of ITEMS_TO_COPY) {
      const src = path.join(PACKAGE_ROOT, item);
      if (!fs.existsSync(src)) {
        if (item === 'SKILL.md') {
          throw new Error(`required file missing from package: ${src}`);
        }
        // Optional piece not present (e.g. a sparse checkout) — skip it.
        continue;
      }
      copyRecursive(src, path.join(targetBase, item));
    }
  } catch (err) {
    console.error(`error: install failed while copying files: ${err.message}`);
    process.exit(1);
  }

  console.log('');
  console.log(`architect-loop installed -> ${targetBase}`);
  console.log('Invoke with /architect-loop at session start.');
}

main();

#!/usr/bin/env node
'use strict';

/**
 * architect-loop installer.
 *
 * Installs two things into two different roots, because Claude Code loads
 * them from two different places:
 *   - the skill  -> ~/.claude/skills/architect-loop  (or --target <dir>)
 *   - the agents -> ~/.claude/agents/                (or --agents-target <dir>)
 * The agent definitions are the only place `effort` can be set per role, so
 * skipping them (--no-agents) leaves effort inheritance unfixed, see
 * SKILL.md section 2a.
 *
 * Pure Node stdlib (fs, path, os): no dependencies, no network calls, no
 * telemetry.
 *
 * Usage:
 *   npx github:masood-ahmed-k/architect-loop
 *   node scripts/install.js                        (from a local clone)
 *   node scripts/install.js --target <dir>         (skill somewhere else, e.g. for testing)
 *   node scripts/install.js --agents-target <dir>  (agents somewhere else)
 *   node scripts/install.js --no-agents            (skill only, not recommended)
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
// excludes package.json / scripts/install.js / node_modules / .git: those
// are packaging artifacts, not skill content. agents/ is handled separately
// because it installs to a different root.
const ITEMS_TO_COPY = [
  'SKILL.md',
  'references',
  path.join('scripts', 'quiet.py'),
  path.join('scripts', 'configure-agents.py'),
  path.join('scripts', 'set-effort.py'),
  path.join('scripts', 'cost-report.py'),
  'README.md',
  'LICENSE',
];

function parseArgs(argv) {
  const args = { target: null, agentsTarget: null, noAgents: false };
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === '--target' || arg === '-t') {
      args.target = argv[i + 1];
      i++;
    } else if (arg.startsWith('--target=')) {
      args.target = arg.slice('--target='.length);
    } else if (arg === '--agents-target') {
      args.agentsTarget = argv[i + 1];
      i++;
    } else if (arg.startsWith('--agents-target=')) {
      args.agentsTarget = arg.slice('--agents-target='.length);
    } else if (arg === '--no-agents') {
      args.noAgents = true;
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
    '  npx github:masood-ahmed-k/architect-loop [--target <dir>] [--agents-target <dir>] [--no-agents]',
    '',
    'Options:',
    '  --target <dir>         Install the skill into <dir> instead of ~/.claude/skills/architect-loop',
    '  --agents-target <dir>  Install the agent definitions into <dir> instead of ~/.claude/agents',
    '  --no-agents            Skip the agent definitions (leaves effort inheritance unfixed, see SKILL.md section 2a)',
    '  -h, --help              Show this help',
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

function resolveHome() {
  let home;
  try {
    home = os.homedir();
  } catch (err) {
    home = null;
  }

  if (!home || typeof home !== 'string' || home.length === 0) {
    console.error('error: could not resolve a home directory (os.homedir() failed or returned empty).');
    console.error('Install to specific locations instead: npx github:masood-ahmed-k/architect-loop --target <dir> --agents-target <dir>');
    process.exit(1);
  }
  return home;
}

function resolveTargetBase(explicitTarget) {
  if (explicitTarget) {
    return path.resolve(explicitTarget);
  }
  return path.join(resolveHome(), '.claude', 'skills', SKILL_NAME);
}

function resolveAgentsTarget(explicitTarget) {
  if (explicitTarget) {
    return path.resolve(explicitTarget);
  }
  return path.join(resolveHome(), '.claude', 'agents');
}

function installAgents(agentsTarget) {
  const agentsSrc = path.join(PACKAGE_ROOT, 'agents');
  if (!fs.existsSync(agentsSrc)) {
    console.error('warning: no agents/ directory in this package, skipping agent install.');
    console.error('Dispatches will inherit the architect session\'s effort level (see SKILL.md section 2a).');
    return [];
  }

  // Only this package's own files (architect-loop-*.md), so a re-install
  // never overwrites an agent the user wrote.
  const agentFiles = fs.readdirSync(agentsSrc).filter(
    (f) => f.startsWith(SKILL_NAME + '-') && f.endsWith('.md')
  );

  fs.mkdirSync(agentsTarget, { recursive: true });
  for (const f of agentFiles) {
    fs.copyFileSync(path.join(agentsSrc, f), path.join(agentsTarget, f));
  }
  return agentFiles;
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
        // Optional piece not present (e.g. a sparse checkout): skip it.
        continue;
      }
      copyRecursive(src, path.join(targetBase, item));
    }
  } catch (err) {
    console.error(`error: install failed while copying files: ${err.message}`);
    process.exit(1);
  }

  let installedAgents = [];
  if (!args.noAgents) {
    try {
      installedAgents = installAgents(resolveAgentsTarget(args.agentsTarget));
    } catch (err) {
      console.error(`error: install failed while copying agents: ${err.message}`);
      process.exit(1);
    }
  }

  console.log('');
  console.log(`architect-loop installed -> ${targetBase}`);
  if (installedAgents.length > 0) {
    console.log(`agents installed        -> ${resolveAgentsTarget(args.agentsTarget)} (${installedAgents.join(', ')})`);
  } else if (args.noAgents) {
    console.log('agents skipped (--no-agents), dispatches will inherit the architect session\'s effort level.');
  }
  console.log('Invoke with /architect-loop at session start.');
}

main();

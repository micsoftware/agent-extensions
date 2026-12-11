#!/usr/bin/env node
import { existsSync, mkdtempSync, readFileSync, cpSync, mkdirSync, rmSync } from 'node:fs';
import { homedir, tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { spawnSync } from 'node:child_process';
import { createInterface } from 'node:readline/promises';

const DEFAULT_SOURCE = 'https://github.com/micsoftware/agent-extensions.git';
const AGENTS = ['codex', 'claude-code', 'opencode', 'github-copilot'];

function usage() {
  console.log(`Usage: mic-agent-extensions install [options]

  --source PATH|GIT_URL  Local checkout or Git URL
  --ref REF              Git tag or branch to install
  --agent AGENT          codex, claude-code, opencode, or github-copilot; repeatable
  --skill NAME           Install one skill; repeatable (default: all)
  --scope user|project   Install location (default: user)
  --project-dir PATH     Project install root (default: current directory)
  --yes                  Skip confirmation; requires --agent
  --force                Replace previously installed skills
  --dry-run              Show destinations without writing`);
}

function parseArgs(argv) {
  const args = { source: DEFAULT_SOURCE, ref: null, agents: [], skills: [], scope: 'user', projectDir: process.cwd(), yes: false, force: false, dryRun: false };
  if (argv[0] === 'install') argv = argv.slice(1);
  if (argv.includes('--help') || argv.includes('-h')) { usage(); process.exit(0); }
  const values = new Map([['--source', 'source'], ['--ref', 'ref'], ['--agent', 'agents'], ['--skill', 'skills'], ['--scope', 'scope'], ['--project-dir', 'projectDir']]);
  for (let index = 0; index < argv.length; index++) {
    const flag = argv[index];
    if (values.has(flag)) {
      const value = argv[++index];
      if (!value || value.startsWith('--')) throw new Error(`Missing value for ${flag}`);
      const key = values.get(flag);
      if (key === 'agents' || key === 'skills') args[key].push(value);
      else args[key] = value;
    } else if (flag === '--yes') args.yes = true;
    else if (flag === '--force') args.force = true;
    else if (flag === '--dry-run') args.dryRun = true;
    else throw new Error(`Unknown argument: ${flag}`);
  }
  if (!['user', 'project'].includes(args.scope)) throw new Error('Scope must be user or project');
  if (args.agents.some(agent => !AGENTS.includes(agent))) throw new Error(`Agent must be one of: ${AGENTS.join(', ')}`);
  return args;
}

async function ask(question) {
  const terminal = createInterface({ input: process.stdin, output: process.stdout });
  try { return (await terminal.question(question)).trim(); }
  finally { terminal.close(); }
}

async function chooseAgents(args) {
  if (args.agents.length) return [...new Set(args.agents)];
  if (args.yes || !process.stdin.isTTY) throw new Error('Select at least one --agent in non-interactive mode');
  console.log('Choose coding agents (comma-separated numbers):');
  AGENTS.forEach((agent, index) => console.log(`  ${index + 1}. ${agent}`));
  const answer = await ask('Agents: ');
  const selected = answer.split(',').map(value => value.trim());
  if (!selected.length || selected.some(value => !/^[1-4]$/.test(value))) throw new Error('Invalid agent selection');
  return [...new Set(selected.map(value => AGENTS[Number(value) - 1]))];
}

function destination(agent, scope, projectDir) {
  const root = scope === 'user' ? homedir() : resolve(projectDir);
  if (agent === 'codex') return join(root, '.codex', 'skills');
  if (agent === 'claude-code') return join(root, '.claude', 'skills');
  if (agent === 'github-copilot') return join(root, scope === 'user' ? '.copilot' : '.github', 'skills');
  return join(root, '.agents', 'skills');
}

function checkout(source, ref) {
  if (existsSync(source)) {
    if (ref) throw new Error('--ref is only supported with a Git URL');
    return { root: resolve(source), temporary: null };
  }
  if (ref?.startsWith('-')) throw new Error('--ref cannot start with a hyphen');
  const temporary = mkdtempSync(join(tmpdir(), 'mic-agent-extensions-'));
  const root = join(temporary, 'repo');
  const commands = [['clone', '--quiet', '--depth', '1', ...(ref ? ['--no-checkout'] : []), source, root]];
  if (ref) {
    commands.push(['-C', root, 'fetch', '--quiet', '--depth', '1', 'origin', ref]);
    commands.push(['-C', root, 'checkout', '--quiet', '--detach', 'FETCH_HEAD^{}']);
  }
  try {
    for (const command of commands) {
      const result = spawnSync('git', command, { stdio: 'inherit' });
      if (result.status !== 0) throw new Error(`Git command failed${result.error ? `: ${result.error.message}` : ''}`);
    }
  } catch (error) {
    rmSync(temporary, { recursive: true, force: true });
    throw error;
  }
  return { root, temporary };
}

function loadManifest(root) {
  const manifest = JSON.parse(readFileSync(join(root, 'install-manifest.json'), 'utf8'));
  if (manifest.schemaVersion !== 1 || JSON.stringify(manifest.agents) !== JSON.stringify(AGENTS)) throw new Error('Unsupported install manifest');
  if (!Array.isArray(manifest.skills) || !manifest.skills.length || manifest.skills.some(name => typeof name !== 'string' || !name || name === '.' || name === '..' || name.includes('/') || name.includes('\\'))) throw new Error('Invalid skill list in install manifest');
  for (const name of manifest.skills) if (!existsSync(join(root, 'skills', name, 'SKILL.md'))) throw new Error(`Skill is missing SKILL.md: ${name}`);
  return manifest.skills;
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const agents = await chooseAgents(args);
  const { root, temporary } = checkout(args.source, args.ref);
  try {
    const available = loadManifest(root);
    const selected = [...new Set(args.skills.length ? args.skills : available)];
    const unknown = selected.filter(name => !available.includes(name));
    if (unknown.length) throw new Error(`Unknown skills: ${unknown.join(', ')}`);
    const targets = agents.flatMap(agent => selected.map(name => ({ agent, name, path: join(destination(agent, args.scope, args.projectDir), name) })));
    for (const target of targets) console.log(`${target.agent}: ${target.name} -> ${target.path}`);
    const conflicts = targets.filter(target => existsSync(target.path)).map(target => target.path);
    if (conflicts.length && !args.force) throw new Error(`Already installed; use --force to replace: ${conflicts.join(', ')}`);
    if (args.dryRun) return;
    if (!args.yes && !process.stdin.isTTY) throw new Error('Pass --yes to install in non-interactive mode');
    if (!args.yes && process.stdin.isTTY && !['y', 'yes'].includes((await ask('Install these skills? [y/N] ')).toLowerCase())) { console.log('Cancelled'); return; }
    for (const target of targets) {
      mkdirSync(resolve(target.path, '..'), { recursive: true });
      if (existsSync(target.path)) rmSync(target.path, { recursive: true, force: true });
      cpSync(join(root, 'skills', target.name), target.path, { recursive: true, dereference: true });
    }
    console.log(`Installed ${selected.length} skill(s) for ${agents.length} agent(s).`);
  } finally {
    if (temporary) rmSync(temporary, { recursive: true, force: true });
  }
}

main().catch(error => { console.error(`mic-agent-extensions: ${error.message}`); process.exitCode = 1; });

/**
 * Contract check: compares what the running backend really sends with the types the
 * mobile app expects (mobile/src/api/types.ts). A mismatch here is a bug waiting to
 * show up on a phone as a blank field or a crash.
 *
 * Usage (Command Prompt, backend running, demo data loaded):
 *   cd C:\Users\Sugam\projects\smart-municipal
 *   node tools\contract_check.js
 * Optional: set API_URL (default http://127.0.0.1:5000/api) and DEMO_PASSWORD.
 */
const path = require('path');
const ts = require(path.join(__dirname, '..', 'mobile', 'node_modules', 'typescript'));

const API = (process.env.API_URL || 'http://127.0.0.1:5000/api').replace(/\/$/, '');
const PASSWORD = process.env.DEMO_PASSWORD || 'DemoPass123';

// ---------- read the app's types ----------
const typesFile = path.join(__dirname, '..', 'mobile', 'src', 'api', 'types.ts');
const program = ts.createProgram([typesFile], { strict: true, noEmit: true, skipLibCheck: true });
const checker = program.getTypeChecker();
const source = program.getSourceFile(typesFile);
const declared = {};
ts.forEachChild(source, (node) => {
  if (ts.isTypeAliasDeclaration(node)) declared[node.name.text] = checker.getTypeAtLocation(node.name);
});

let problems = 0;
let checks = 0;
const notes = new Set();

function fail(where, message) {
  problems += 1;
  console.log(`  MISMATCH ${where}: ${message}`);
}

function compare(type, value, where) {
  checks += 1;
  // union: strip null/undefined first
  if (type.isUnion() && !(type.flags & ts.TypeFlags.Boolean)) {
    const parts = type.types;
    const nullable = parts.some((t) => t.flags & (ts.TypeFlags.Null | ts.TypeFlags.Undefined));
    if (value === null || value === undefined) {
      if (!nullable) fail(where, `is ${value} but the app does not expect null`);
      return;
    }
    const rest = parts.filter((t) => !(t.flags & (ts.TypeFlags.Null | ts.TypeFlags.Undefined)));
    if (rest.every((t) => t.isStringLiteral())) {
      if (!rest.some((t) => t.value === value)) fail(where, `"${value}" is not one of ${rest.map((t) => `"${t.value}"`).join(', ')}`);
      return;
    }
    if (rest.length === 1) return compare(rest[0], value, where);
    return; // other unions: not checked
  }
  if (value === null || value === undefined) {
    if (type.flags & ts.TypeFlags.Any) return;
    return fail(where, `is ${value} but the app does not expect null`);
  }
  if (type.flags & ts.TypeFlags.String) return typeof value === 'string' || fail(where, `expected string, got ${typeof value}`);
  if (type.flags & ts.TypeFlags.Number) return typeof value === 'number' || fail(where, `expected number, got ${typeof value}`);
  if (type.flags & ts.TypeFlags.Boolean || type.flags & ts.TypeFlags.BooleanLiteral)
    return typeof value === 'boolean' || fail(where, `expected boolean, got ${typeof value}`);
  if (type.isStringLiteral()) return value === type.value || fail(where, `"${value}" is not "${type.value}"`);
  if (checker.isArrayType(type)) {
    if (!Array.isArray(value)) return fail(where, 'expected a list');
    const element = checker.getTypeArguments(type)[0];
    value.slice(0, 30).forEach((item, i) => compare(element, item, `${where}[${i}]`));
    return;
  }
  if (checker.isTupleType && checker.isTupleType(type)) return;
  if (type.getStringIndexType && type.getStringIndexType()) {
    // Record<string, X>: check every value
    if (typeof value !== 'object') return fail(where, 'expected an object');
    const inner = type.getStringIndexType();
    Object.entries(value).forEach(([k, v]) => compare(inner, v, `${where}.${k}`));
    return;
  }
  const props = checker.getPropertiesOfType(type);
  if (props.length === 0) return; // unknown / object: nothing to check
  if (typeof value !== 'object' || Array.isArray(value)) return fail(where, 'expected an object');
  for (const prop of props) {
    const propType = checker.getTypeOfSymbol(prop);
    const optional = (prop.flags & ts.SymbolFlags.Optional) !== 0;
    if (!(prop.name in value)) {
      if (!optional) fail(`${where}.${prop.name}`, 'the server did not send this field');
      continue;
    }
    compare(propType, value[prop.name], `${where}.${prop.name}`);
  }
  const known = new Set(props.map((p) => p.name));
  for (const key of Object.keys(value)) if (!known.has(key)) notes.add(where.replace(/#\d+/g, '').replace(/\[\d+\]/g, '[]') + '.' + key);
}

// ---------- talk to the backend ----------
async function call(token, route) {
  const response = await fetch(API + route, { headers: token ? { authorization: `Bearer ${token}` } : {} });
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new Error(`${route} answered ${response.status}: ${JSON.stringify(body && body.error)}`);
  return body;
}
async function login(email) {
  const response = await fetch(API + '/auth/login', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email, password: PASSWORD }),
  });
  const body = await response.json();
  if (!response.ok) throw new Error(`login ${email}: ${JSON.stringify(body.error)}`);
  return body.data;
}

async function check(token, route, typeName, { list = false, label } = {}) {
  const body = await call(token, route);
  let type = declared[typeName];
  if (!type) throw new Error(`type ${typeName} not found in types.ts`);
  console.log(`  ${route}  ->  ${typeName}${list ? '[]' : ''}`);
  const data = body.data;
  if (list) {
    if (!Array.isArray(data)) return fail(route, 'expected a list in data');
    if (data.length === 0) notes.add(`${route} returned an empty list, so nothing was compared`);
    data.forEach((item, i) => compare(type, item, `${label || typeName}[${i}]`));
  } else {
    compare(type, data, label || typeName);
  }
  return data;
}

(async () => {
  console.log(`Contract check against ${API}\n`);
  const engineer = await login('engineer@smartmunicipal.test');
  const officer = await login('officer@smartmunicipal.test');
  const admin = await login('admin@smartmunicipal.test');
  const E = engineer.access_token, O = officer.access_token, A = admin.access_token;

  console.log('Engineer');
  compare(declared.User, engineer.user, 'login.user');
  await check(E, '/auth/me', 'User');
  const inspections = await check(E, '/inspections?per_page=50', 'InspectionSummary', { list: true });
  for (const item of inspections.slice(0, 20)) {
    await check(E, `/inspections/${item.id}`, 'Inspection', { label: `Inspection#${item.id}` });
    try {
      await check(E, `/inspections/${item.id}/detections`, 'DetectionResult', { label: `DetectionResult#${item.id}` });
    } catch (e) {
      if (!/no_detection/.test(e.message)) throw e;
    }
  }
  if (inspections[0]) await check(E, `/inspections/nearby?latitude=${inspections[0].latitude}&longitude=${inspections[0].longitude}`, 'NearbyInspection', { list: true });
  await check(E, '/dashboard/engineer', 'EngineerDashboard');
  await check(E, '/locations?limit=1000', 'MapLocation', { list: true });
  const tasks = await check(E, '/maintenance?per_page=50', 'TaskSummary', { list: true });
  for (const t of tasks.slice(0, 15)) await check(E, `/maintenance/${t.id}`, 'TaskDetail', { label: `TaskDetail#${t.id}` });
  await check(E, '/users/officers', 'Officer', { list: true });
  const reports = await check(E, '/reports?per_page=50', 'ReportSummary', { list: true });
  for (const r of reports.slice(0, 10)) await check(E, `/reports/${r.id}`, 'ReportDetail', { label: `ReportDetail#${r.id}` });
  if (reports[0]) await check(E, `/reports?inspection_id=${reports[0].inspection_id}`, 'ReportSummary', { list: true });

  console.log('\nOfficer');
  await check(O, '/auth/me', 'User');
  await check(O, '/dashboard/maintenance', 'MaintenanceDashboard');
  const mine = await check(O, '/maintenance?per_page=50', 'TaskSummary', { list: true });
  for (const t of mine.slice(0, 10)) await check(O, `/maintenance/${t.id}`, 'TaskDetail', { label: `OfficerTaskDetail#${t.id}` });

  console.log('\nAdministrator');
  await check(A, '/dashboard/admin', 'AdminDashboard');
  await check(A, '/users?per_page=50', 'User', { list: true });
  await check(A, '/audit-logs?per_page=50', 'AuditEntry', { list: true });
  await check(A, '/inspections?per_page=50', 'InspectionSummary', { list: true, label: 'AdminInspectionSummary' });

  console.log(`\n${checks} values compared.`);
  if (notes.size) {
    console.log('\nNotes (sent by the server but not used by the app, or nothing to compare):');
    [...notes].sort().forEach((n) => console.log('  ' + n));
  }
  console.log(problems === 0 ? '\nRESULT: the backend and the app agree.' : `\nRESULT: ${problems} mismatch(es) found.`);
  process.exit(problems === 0 ? 0 : 1);
})().catch((e) => {
  console.log('Could not finish:', e.message);
  process.exit(2);
});

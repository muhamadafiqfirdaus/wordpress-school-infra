"""Checks a Terraform plan (JSON form) against the requirements of the test.

Usage, with this file copied into the wordpress-school-infra folder:
    terraform plan -out=school.tfplan
    terraform show -json school.tfplan > plan.json
    python check_plan.py plan.json

Read-only: it only reads the JSON file and prints PASS or FAIL for each check.
The exit code is 0 when every check passes and 1 otherwise.
"""
import json
import sys

raw = open(sys.argv[1], 'rb').read()
# Windows PowerShell 5 writes ">" redirects as UTF-16; other shells write UTF-8
encoding = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'
plan = json.loads(raw.decode(encoding))
changes = {c['address']: c for c in plan['resource_changes'] if c.get('mode') == 'managed'}
results = []


def after(addr):
    return changes[addr]['change']['after']


def of_type(rtype, module=None):
    return [c for c in changes.values()
            if c['type'] == rtype and (module is None or c.get('module_address') == f'module.{module}')]


def check(group, what, expected, actual):
    """Record one check. Checks are numbered B01, B02, ... in the order they run.

    `group` is a short label for the area being checked. It is there for the
    reader of this file and is not printed.
    """
    ok = expected == actual
    results.append((f'B{len(results) + 1:02d}', what, expected, actual, ok))


def config(module, address):
    """Configuration block (expressions as written in the code) of one resource or data source."""
    res = plan['configuration']['root_module']['module_calls'][module]['module']['resources']
    return next(r for r in res if r['address'] == address)['expressions']


def refs(expr):
    return sorted(expr.get('references', []))


# ------------------------------------------------------------------ totals
actions = [tuple(c['change']['actions']) for c in changes.values()]
check('C01', 'Resources to create', 54, actions.count(('create',)))
check('C02', 'Resources to change or destroy', 0, len([a for a in actions if a != ('create',)]))
per_module = {}
for c in changes.values():
    m = c['module_address'].split('.')[1]
    per_module[m] = per_module.get(m, 0) + 1
check('C03', 'Resources per module',
      {'acm_alb': 1, 'acm_cloudfront': 1, 'alb': 3, 'cdn': 1, 'compute': 6, 'database': 2, 'iam': 4,
       'network': 26, 'security': 10}, dict(sorted(per_module.items())))
check('C04', 'Root outputs', 9, len(plan['planned_values']['outputs']))

# ------------------------------------------------------------------ CloudFront
cf = after('module.cdn.aws_cloudfront_distribution.this')
check('CF1', 'CloudFront enabled, alias is the site domain', (True, ['school.example.com']), (cf['enabled'], cf['aliases']))
vpp = [cf['default_cache_behavior'][0]['viewer_protocol_policy']] + [b['viewer_protocol_policy'] for b in cf['ordered_cache_behavior']]
check('CF2', 'Viewer protocol policy on all 3 behaviours', ['redirect-to-https'] * 3, vpp)
vc = cf['viewer_certificate'][0]
check('CF3', 'Viewer certificate: minimum TLS version, method', ('TLSv1.2_2021', 'sni-only'),
      (vc['minimum_protocol_version'], vc['ssl_support_method']))
oc = cf['origin'][0]['custom_origin_config'][0]
check('CF4', 'Origin protocol policy and TLS versions', ('https-only', ['TLSv1.2']),
      (oc['origin_protocol_policy'], oc['origin_ssl_protocols']))
check('CF5', 'Cached paths', ['/wp-content/*', '/wp-includes/*'], sorted(b['path_pattern'] for b in cf['ordered_cache_behavior']))
check('CF6', 'Behaviours point at the declared origin', {cf['origin'][0]['origin_id']},
      {cf['default_cache_behavior'][0]['target_origin_id']} | {b['target_origin_id'] for b in cf['ordered_cache_behavior']})

# ------------------------------------------------------------------ certificates
for call, region in (('acm_alb', 'ap-southeast-1'), ('acm_cloudfront', 'us-east-1')):
    a = after(f'module.{call}.aws_acm_certificate.this')
    check(f'AC-{call}', f'Certificate {call}: region, validation, domain', (region, 'DNS', 'school.example.com'),
          (a['region'], a['validation_method'], a['domain_name']))
check('AC3', 'Load balancer uses the acm_alb certificate',
      ['module.acm_alb.certificate_arn'],
      [r for r in refs(plan['configuration']['root_module']['module_calls']['alb']['expressions']['certificate_arn']) if r.endswith('certificate_arn')])
check('AC4', 'CloudFront uses the acm_cloudfront certificate',
      ['module.acm_cloudfront.certificate_arn'],
      [r for r in refs(plan['configuration']['root_module']['module_calls']['cdn']['expressions']['certificate_arn']) if r.endswith('certificate_arn')])

# ------------------------------------------------------------------ load balancer
lb = after('module.alb.aws_lb.this')
check('LB1', 'Load balancer: type, internal, drop invalid headers', ('application', False, True),
      (lb['load_balancer_type'], lb['internal'], lb['drop_invalid_header_fields']))
listeners = of_type('aws_lb_listener')
ls = listeners[0]['change']['after']
check('LB2', 'Listeners (count, port, protocol, policy)', (1, 443, 'HTTPS', 'ELBSecurityPolicy-TLS13-1-2-2021-06'),
      (len(listeners), ls['port'], ls['protocol'], ls['ssl_policy']))
tg = after('module.alb.aws_lb_target_group.app')
hc = tg['health_check'][0]
check('LB3', 'Target group: port, protocol', (80, 'HTTP'), (tg['port'], tg['protocol']))
check('LB4', 'Health check: path, codes, interval, unhealthy after', ('/', '200-399', 30, 3),
      (hc['path'], hc['matcher'], hc['interval'], hc['unhealthy_threshold']))

# ------------------------------------------------------------------ auto scaling
asg = after('module.compute.aws_autoscaling_group.app')
check('AS1', 'Auto Scaling group: minimum, maximum', (1, 4), (asg['min_size'], asg['max_size']))
check('AS2', 'Health check type and grace period', ('ELB', 300), (asg['health_check_type'], asg['health_check_grace_period']))
for name, op, thr in (('cpu_high', 'GreaterThanThreshold', 80), ('cpu_low', 'LessThanThreshold', 40)):
    al = after(f'module.compute.aws_cloudwatch_metric_alarm.{name}')
    check(f'AS-{name}', f'Alarm {name}: metric, statistic, operator, threshold, period, periods',
          ('AWS/EC2', 'CPUUtilization', 'Average', op, thr, 300, 6),
          (al['namespace'], al['metric_name'], al['statistic'], al['comparison_operator'], al['threshold'],
           al['period'], al['evaluation_periods']))
for name, adj in (('scale_out', 1), ('scale_in', -1)):
    po = after(f'module.compute.aws_autoscaling_policy.{name}')
    check(f'AS-{name}', f'Policy {name}: type, adjustment, cooldown', ('SimpleScaling', 'ChangeInCapacity', adj, 300),
          (po['policy_type'], po['adjustment_type'], po['scaling_adjustment'], po['cooldown']))
for alarm, policy in (('cpu_high', 'scale_out'), ('cpu_low', 'scale_in')):
    r = refs(config('compute', f'aws_cloudwatch_metric_alarm.{alarm}')['alarm_actions'])
    check(f'AS-{alarm}-action', f'Alarm {alarm} triggers policy {policy}', True, f'aws_autoscaling_policy.{policy}' in r)

# ------------------------------------------------------------------ launch template
lt = after('module.compute.aws_launch_template.app')
ebs = lt['block_device_mappings'][0]['ebs'][0]
check('LT1', 'Server size', 't3.micro', lt['instance_type'])
check('LT2', 'Server disk: encrypted, type, size', ('true', 'gp3', 20), (ebs['encrypted'], ebs['volume_type'], ebs['volume_size']))
check('LT3', 'Instance metadata tokens (IMDSv2)', 'required', lt['metadata_options'][0]['http_tokens'])
check('LT4', 'SSH key pair on the servers', None, lt.get('key_name'))

# ------------------------------------------------------------------ database
db = after('module.database.aws_db_instance.this')
check('DB1', 'Database engine and version', ('mysql', '8.4'), (db['engine'], db['engine_version']))
check('DB2', 'Multi-AZ', True, db['multi_az'])
check('DB3', 'Storage encrypted', True, db['storage_encrypted'])
check('DB4', 'Publicly accessible', False, db['publicly_accessible'])
check('DB5', 'Password managed by RDS; no password in the plan', (True, None), (db['manage_master_user_password'], db.get('password')))
check('DB6', 'Deletion protection, backup days, skip final snapshot', (True, 7, False),
      (db['deletion_protection'], db['backup_retention_period'], db['skip_final_snapshot']))

# ------------------------------------------------------------------ network
check('NW1', 'VPC address range', '10.0.0.0/16', after('module.network.aws_vpc.this')['cidr_block'])
subnets = {(c['name'], c['change']['after']['cidr_block'], c['change']['after']['availability_zone'])
           for c in of_type('aws_subnet')}
check('NW2', 'Six subnets: tier, range, zone',
      {('public', '10.0.0.0/24', 'ap-southeast-1a'), ('public', '10.0.1.0/24', 'ap-southeast-1b'),
       ('app', '10.0.10.0/24', 'ap-southeast-1a'), ('app', '10.0.11.0/24', 'ap-southeast-1b'),
       ('db', '10.0.20.0/24', 'ap-southeast-1a'), ('db', '10.0.21.0/24', 'ap-southeast-1b')}, subnets)
check('NW3', 'Subnets that give servers a public address', 0,
      len([c for c in of_type('aws_subnet') if c['change']['after']['map_public_ip_on_launch']]))
check('NW4', 'NAT gateways', 1, len(of_type('aws_nat_gateway')))
route_target = {}
for name in ('public', 'app', 'db'):
    ch = changes[f'module.network.aws_route_table.{name}']['change']
    if ch['after'].get('route') is None:
        # no route block is written in the code for this table
        route_target[name] = 'none'
    else:
        # the target of the 0.0.0.0/0 route is the attribute whose value is "known after apply"
        route_target[name] = ','.join(sorted(ch['after_unknown']['route'][0]))
check('NW5', 'Default route target per tier', {'public': 'gateway_id', 'app': 'nat_gateway_id', 'db': 'none'}, route_target)


def covers(rule, port):
    return rule['from_port'] is not None and rule['from_port'] <= port <= rule['to_port']


acl_rules = []
for c in of_type('aws_network_acl'):
    a = c['change']['after']
    # the database ACL has no inline rules; its rules are separate aws_network_acl_rule resources
    acl_rules += [(c['name'], 'in', r) for r in a.get('ingress') or []]
    acl_rules += [(c['name'], 'out', r) for r in a.get('egress') or []]
check('NW7', 'Inbound network ACL rules that allow port 22', 0,
      len([1 for n, d, r in acl_rules if d == 'in' and covers(r, 22)]))
dbacl = [c['change']['after'] for c in of_type('aws_network_acl_rule')]
check('NW8', 'Database ACL: inbound ports and sources',
      ([3306, 3306], ['10.0.10.0/24', '10.0.11.0/24']),
      (sorted(r['from_port'] for r in dbacl if not r['egress']), sorted(r['cidr_block'] for r in dbacl if not r['egress'])))
check('NW9', 'Database ACL: outbound destinations', ['10.0.10.0/24', '10.0.11.0/24'],
      sorted(r['cidr_block'] for r in dbacl if r['egress']))

# ------------------------------------------------------------------ security groups
check('SG1', 'Security groups', ['alb', 'app', 'db'], sorted(c['name'] for c in of_type('aws_security_group')))
ing = {c['name']: c['change']['after'] for c in of_type('aws_vpc_security_group_ingress_rule')}
egr = {c['name']: c['change']['after'] for c in of_type('aws_vpc_security_group_egress_rule')}


def owner(kind, name):
    r = refs(config('security', f'aws_vpc_security_group_{kind}_rule.{name}')['security_group_id'])
    return next(x.split('.')[1] for x in r if x.startswith('aws_security_group.') and x.count('.') == 1)


check('SG2', 'Inbound rules: group and port',
      [('alb', 443), ('app', 80), ('db', 3306)], sorted((owner('ingress', n), r['from_port']) for n, r in ing.items()))
check('SG3', 'Inbound rules open to an address range', 0, len([1 for r in ing.values() if r.get('cidr_ipv4') or r.get('cidr_ipv6')]))
check('SG4', 'Outbound rules: group and port',
      [('alb', 80), ('app', 80), ('app', 443), ('app', 3306)], sorted((owner('egress', n), r['from_port']) for n, r in egr.items()))
check('SG5', 'Rules that include port 22', 0,
      len([1 for r in list(ing.values()) + list(egr.values()) if r['from_port'] <= 22 <= r['to_port']]))
check('SG6', 'Outbound rules to 0.0.0.0/0 (ports)', [80, 443], sorted(r['from_port'] for r in egr.values() if r.get('cidr_ipv4') == '0.0.0.0/0'))

# ------------------------------------------------------------------ IAM
trust = json.loads(after('module.iam.aws_iam_role.app')['assume_role_policy'])
st = trust['Statement'][0]
check('IA1', 'Who can use the server role', ('Allow', 'sts:AssumeRole', {'Service': 'ec2.amazonaws.com'}),
      (st['Effect'], st['Action'], st['Principal']))
check('IA2', 'Managed policy attached', ['arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore'],
      [c['change']['after']['policy_arn'] for c in of_type('aws_iam_role_policy_attachment')])
doc = config('iam', 'data.aws_iam_policy_document.read_db_secret')['statement'][0]
check('IA3', 'Inline policy: actions', ['secretsmanager:GetSecretValue'], doc['actions']['constant_value'])
check('IA4', 'Inline policy: resource is the database secret only', ['var.db_secret_arn'], refs(doc['resources']))
check('IA5', 'Inline policies on the role', 1, len(of_type('aws_iam_role_policy')))

# ------------------------------------------------------------------ tags
tagged = [c for c in changes.values() if isinstance(c['change']['after'].get('tags_all'), dict)]
missing = [c['address'] for c in tagged
           if not {'Project', 'Environment', 'ManagedBy'} <= set(c['change']['after']['tags_all'])]
check('TG1', f'Resources missing the three standard tags (of {len(tagged)} with tags)', [], missing)

# ------------------------------------------------------------------ app ACL replies (added last to keep numbering)
app_in = after('module.network.aws_network_acl.app')['ingress']
check('NW10', 'App ACL: source allowed on the reply ports 1024-65535', ['0.0.0.0/0'],
      [r['cidr_block'] for r in app_in if r['from_port'] == 1024 and r['to_port'] == 65535])

# ------------------------------------------------------------------ report
width = max(len(r[1]) for r in results)
for cid, what, expected, actual, ok in results:
    print(f'{"PASS" if ok else "FAIL"}  {cid}  {what:<{width}}  {actual}')
    if not ok:
        print(f'      expected: {expected}')
passed = sum(1 for r in results if r[4])
print(f'\n{passed} of {len(results)} checks passed')
sys.exit(0 if passed == len(results) else 1)

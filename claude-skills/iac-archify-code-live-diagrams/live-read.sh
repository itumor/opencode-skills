#!/usr/bin/env bash
# Read-only live snapshot of one EKS cluster + its account for an Archify LIVE diagram.
# Usage: AWS_CONFIG_FILE=.. C=.. RO=.. ADM=.. [R=..] bash live-read.sh
# AWS side: $RO (describe/list). In-cluster: $ADM via SSM port-forward, kubectl get + helm list only. Ask the user before using an admin role.
set -uo pipefail
export AWS_CONFIG_FILE=${AWS_CONFIG_FILE:?set AWS_CONFIG_FILE (file with RO + ADM profiles)}
export AWS_PAGER=""
C=${C:?set C=<cluster>}; R=${R:-us-west-2}; RO=${RO:?set RO=<read-only profile>}; ADM=${ADM:?set ADM=<profile with EKS access entry>}
OUT=${OUT_BASE:-$PWD/.archify/live}/$(date -u +%Y%m%dT%H%M%SZ)
mkdir -p "$OUT"
ro()  { aws --profile $RO --region $R "$@"; }
adm() { aws --profile $ADM --region $R "$@"; }
j() { local f=$1; shift; "$@" --output json >"$OUT/$f.json" 2>"$OUT/$f.err"; echo "$f rc=$?"; }

echo "== AWS side"
j sts            ro sts get-caller-identity
j eks            ro eks describe-cluster --name $C
j addons         ro eks list-addons --cluster-name $C
for a in $(jq -r '.addons[]' "$OUT/addons.json" 2>/dev/null); do
  j "addon-$a" ro eks describe-addon --cluster-name $C --addon-name "$a"
done
j nodegroups     ro eks list-nodegroups --cluster-name $C
for n in $(jq -r '.nodegroups[]' "$OUT/nodegroups.json" 2>/dev/null); do
  j "ng-$n" ro eks describe-nodegroup --cluster-name $C --nodegroup-name "$n" --query 'nodegroup.{name:nodegroupName,types:instanceTypes,scaling:scalingConfig,status:status,ami:amiType}'
done
j access         ro eks list-access-entries --cluster-name $C
j podid          ro eks list-pod-identity-associations --cluster-name $C
j iamroles       ro iam list-roles --page-size 200 --query "Roles[?contains(RoleName,'$C')].RoleName"
for r in $(jq -r '.[]' "$OUT/iamroles.json" 2>/dev/null); do
  j "role-$r" ro iam get-role --role-name "$r" --query 'Role.AssumeRolePolicyDocument.Statement[].Condition'
done
j codecommit     ro codecommit list-repositories
j cc-templates   ro codecommit list-approval-rule-templates
j cc-assoc       ro codecommit list-associated-approval-rule-templates-for-repository --repository-name $C-argocd
j ecr            ro ecr describe-repositories --page-size 200 --query 'repositories[].repositoryName'
j ecr-ptc        ro ecr describe-pull-through-cache-rules
j secrets        ro secretsmanager list-secrets --page-size 100 --query 'SecretList[].Name'
VPC=$(jq -r '.cluster.resourcesVpcConfig.vpcId' "$OUT/eks.json")
j vpce           ro ec2 describe-vpc-endpoints --filters Name=vpc-id,Values=$VPC --query 'VpcEndpoints[].{svc:ServiceName,type:VpcEndpointType,state:State}'
j nat            ro ec2 describe-nat-gateways --filter Name=vpc-id,Values=$VPC --query 'NatGateways[].{id:NatGatewayId,state:State}'
j igw            ro ec2 describe-internet-gateways --filters Name=attachment.vpc-id,Values=$VPC --query 'InternetGateways[].InternetGatewayId'
j tgwatt         ro ec2 describe-transit-gateway-attachments --filters Name=resource-id,Values=$VPC --query 'TransitGatewayAttachments[].{tgw:TransitGatewayId,state:State}'
j routes         ro ec2 describe-route-tables --filters Name=vpc-id,Values=$VPC --query "RouteTables[].Routes[?DestinationCidrBlock=='0.0.0.0/0'].[NatGatewayId,GatewayId,TransitGatewayId]"
j lbs            ro elbv2 describe-load-balancers --query 'LoadBalancers[].{name:LoadBalancerName,scheme:Scheme,type:Type}'
j tgs            ro elbv2 describe-target-groups --query 'TargetGroups[].{name:TargetGroupName,port:Port,type:TargetType}'

echo "== in-cluster ($ADM, SSM tunnel)"
TMP=$(mktemp -d); export KUBECONFIG=$TMP/kubeconfig
HOST=$(jq -r '.cluster.endpoint' "$OUT/eks.json" | sed 's#https://##')
CA=$(jq -r '.cluster.certificateAuthority.data' "$OUT/eks.json")
NODE=$(adm ssm describe-instance-information --filters "Key=tag:eks:cluster-name,Values=$C" \
  --query 'InstanceInformationList[?PingStatus==`Online`]|[0].InstanceId' --output text)
echo "node=$NODE" | tee "$OUT/tunnel.txt"
if [ -z "$NODE" ] || [ "$NODE" = None ]; then echo "no SSM-online node"; echo "$OUT"; exit 0; fi
adm ssm start-session --target "$NODE" --document-name AWS-StartPortForwardingSessionToRemoteHost \
  --parameters "host=$HOST,portNumber=443,localPortNumber=8443" >"$TMP/ssm.log" 2>&1 &
TUN=$!; trap 'kill $TUN 2>/dev/null; rm -rf "$TMP"' EXIT
for _ in $(seq 30); do nc -z 127.0.0.1 8443 2>/dev/null && break; sleep 1; done
cat >"$KUBECONFIG" <<EOF
apiVersion: v1
kind: Config
clusters: [{name: c, cluster: {server: "https://127.0.0.1:8443", tls-server-name: "$HOST", certificate-authority-data: "$CA"}}]
users: [{name: u, user: {exec: {apiVersion: client.authentication.k8s.io/v1beta1, command: aws, args: [eks, get-token, --cluster-name, $C, --region, $R, --profile, $ADM], env: [{name: AWS_CONFIG_FILE, value: "$AWS_CONFIG_FILE"}]}}}]
contexts: [{name: c, context: {cluster: c, user: u}}]
current-context: c
EOF
k() { local f=$1; shift; kubectl --request-timeout=20s "$@" >"$OUT/$f" 2>"$OUT/$f.err"; echo "$f rc=$?"; }
k k-ns.txt        get ns -L istio-injection
k k-pods.json     get pods -A -o json
k k-deploy.txt    get deploy,sts,ds -A -o custom-columns=NS:.metadata.namespace,KIND:.kind,NAME:.metadata.name,READY:.status.readyReplicas,IMAGE:.spec.template.spec.containers[*].image
k k-cronjobs.txt  get cronjobs -A -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name,SCHED:.spec.schedule,LAST:.status.lastSuccessfulTime
k k-apps.json     get applications.argoproj.io -A -o json
k k-appprojects.json get appprojects.argoproj.io -A -o json
k k-argocd-cm.txt -n argocd get cm argocd-cm -o jsonpath='admin.enabled={.data.admin\.enabled} exec.enabled={.data.exec\.enabled} url={.data.url} oidc_issuer={.data.oidc\.config}'
k k-repo-secrets.txt -n argocd get secret -l argocd.argoproj.io/secret-type -o custom-columns=NAME:.metadata.name,TYPE:.metadata.labels.argocd\.argoproj\.io/secret-type
k k-helm-releases.txt get secret -A -l owner=helm -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name,STATUS:.metadata.labels.status
k k-tgb.txt       get targetgroupbindings.elbv2.k8s.aws -A
k k-css.txt       get clustersecretstores.external-secrets.io
k k-es.txt        get externalsecrets.external-secrets.io -A
k k-istio.txt     get gateways.networking.istio.io,virtualservices.networking.istio.io -A
k k-sa-irsa.txt   get sa -A -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name,ROLE:.metadata.annotations.eks\.amazonaws\.com/role-arn
k k-netpol.txt    get networkpolicy -A
command -v helm >/dev/null && { helm list -A --kubeconfig "$KUBECONFIG" >"$OUT/helm-list.txt" 2>"$OUT/helm-list.err"; echo "helm rc=$?"; }
echo "$OUT"

#!/usr/bin/env bash
# COEXT-114114: create 2 application inference profiles in prod GenAI 236280551743 (us-west-2). User-run, prod mutation.
set -euo pipefail
export AWS_PAGER=
P=(--profile EIS-GenAi-Production --region us-west-2)
ACC=arn:aws:bedrock:us-west-2:236280551743:inference-profile
mk() { # name modelname source
  aws bedrock create-inference-profile "${P[@]}" \
    --inference-profile-name "$1" \
    --model-source "copyFrom=$ACC/$3" \
    --tags key=Type,value=Model key=ModelName,"value=$2" key=UseCase,"value=API DocHub PROD" \
           key=Team,"value=DXP Team" key=Env,value=PROD key=TeamID,value=aws_pnt_dxp@exigengroup.com \
           key=Contact,"value=Ilya Zakharau" key=Issue,value=COEXT-114114 \
    --query inferenceProfileArn --output text
}
mk team-dxp-dochub-haiku5-5-usw2-PROD "Haiku 5.5" us.anthropic.claude-haiku-5-5
mk team-dxp-dochub-luna5-6-usw2-PROD "GPT-5.6 Luna" us.openai.gpt-5.6-luna

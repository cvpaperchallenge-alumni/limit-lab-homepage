# 配備元と AWS 認証の確認

GitHub Actions で手動実行するときは次のブランチを選ぶ。他のブランチやタグでは配備を行わない。

| 操作 | 開発用の環境（develop） | 本番用の環境（main） |
| --- | --- | --- |
| サイトの配備 | site-dev | site-prod |
| Terraform の実行 | terraform-dev | terraform-prod |

## 反映前の確認

1. GitHub の Settings → Environments で、各環境に上表のブランチだけを許可する。タグは許可しない。本番と Terraform の承認者を確認する。環境の保護設定は別途管理する。ワークフロー内の条件だけでは、別のワークフローからの利用を防げない。
2. GitHub が発行する OIDC トークンの対象が sts.amazonaws.com であり、主体が `repo:所有者/リポジトリ:environment:環境名` の形式であることを確認する。主体の形式を変更する場合は先に IAM の条件とテストを見直す。トークン自体は出力しない。
3. AWS に反映する許可が出た後、開発環境から信頼条件を更新する。サイトのビルドには AWS 認証を許可しない。サイトの配備と Terraform がそれぞれの環境でのみ認証できることを確認してから本番へ進む。失敗時は管理者が対象環境の名前と信頼条件の対応を直す。全環境を許可する設定に戻さない。

## 配備せずに AWS 認証を確認する

ワークフローが既定ブランチに入った後、GitHub の Actions → check-aws-identity → Run workflow を開く。開発は `develop` を選ぶ。本番は変更が `main` に入り、本番の確認が承認された後で `main` を選ぶ。ほかのブランチやタグは対象外。

サイトと Terraform のジョブが各環境の承認設定に従って動く。各ジョブは配備と同じロールを使い、セッションのポリシーを `sts:GetCallerIdentity` だけに絞る。リポジトリの取得、S3 への配備、Terraform の実行は行わない。

両方のジョブで `AWS identity verified` と表示されることを確認する。承認待ちやスキップは成功に含めない。アカウントは各環境のロール ARN と照合する。登録した ARN 自体の誤りを見つけるため、事前に AWS 管理者が対象アカウントと登録先を確認する。認証に失敗した場合は GitHub の環境名、ブランチ制限、ロールの信頼条件、登録した ARN を確認する。認証の成功だけでは配備権限までは確認できない。

## ローカルでの検証

Terraform 1.10.3 と uv を使用し、リポジトリのルートで実行する。初期化ではプロバイダーを取得する。テストは一時ディレクトリで IAM ロールの定義を読み、模擬プロバイダーで信頼条件を比較する。AWS の認証情報は不要。

```bash
uv run --with pyyaml python tests/test_deployment.py
uv run --with pyyaml python tests/test_aws_identity.py
terraform -chdir=terraform/dev init -backend=false
terraform -chdir=terraform/prod init -backend=false
bash tests/test_oidc.sh
```

外部の Action を更新するときは、公式リポジトリで対象リリースのコミットを確認し、完全な SHA とコメントの版を一緒に更新する。

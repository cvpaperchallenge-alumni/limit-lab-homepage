# Terraform の実行権限と変更の監視

GitHub Actions の `terraform-deploy-role` は、開発と本番の各 AWS アカウントで既存サイトを保守するために使う。権限は[共通のテンプレート](../terraform/terraform_permissions.tftpl)にまとめ、[開発](../terraform/dev/github_actions_terraform_role.tf)と[本番](../terraform/prod/github_actions_terraform_role.tf)で対象を分ける。

| 対象 | できる操作 |
| --- | --- |
| Terraform の状態とロック | その環境の状態ファイルを読み書きし、専用の DynamoDB テーブルでロックを管理する |
| IAM と GitHub の認証設定 | サイト用と Terraform 用のロール、そのポリシー、GitHub 用の OIDC プロバイダーを読む |
| S3 | サイト用と CDN 用のバケットの設定を確認し、CORS、バケットポリシー、公開防止を変更する。版管理は読み取りのみ |
| CloudFront | サイトと CDN の配信設定を更新する。モジュールが返す ID に従ってレスポンスヘッダーのポリシーも更新する。下層ページ用の CloudFront 関数は対象サイトのものだけを読み取る |
| Route 53 と ACM | 対象ゾーンの DNS レコードを変更する。ゾーンの一覧と米国東部（バージニア北部）の証明書情報を確認する |

このロールでは IAM の変更、別のロールの引き受け、バケットや証明書、配信設定の新規作成・削除はできない。サイトのファイルを直接書き換える権限も付与しない。ただし DNS やバケットポリシー、配信先、状態ファイルの変更はサイト全体に影響する。計画だけの実行にも同じロールを使うため、実行元の制限と承認を維持する。

## 初回の切り替え

以下は AWS への反映を別途承認した後の手順。GitHub Actions のロール自身に権限を変更させない。

1. 開発環境から始め、作業中は配備を止める。GitHub の環境別認証と承認の設定、CloudFront のヘッダーポリシーと下層ページ用の関数の作成が終わっていることを確認する。管理者は現在の IAM 設定、状態ファイルのバージョン、復旧用の管理者アクセスを確認する。別途付与された権限も点検する。
2. 管理者は対象アカウントに別の認証経路で入り、承認済みのコードと既存の状態ファイルで変更計画を確認する。本番では開発用 DNS の委任情報を従来どおり指定する。管理者ポリシーの解除と保守用ポリシーの追加以外に想定外の変更があれば中止する。状態ファイルに改変の疑いがあれば履歴と実際のリソースを照合する。
3. 管理者が確認済みの変更を適用する。管理者ポリシーが外れ、対象のロールに保守用の権限だけが残ったことを確認する。GitHub Actions から計画だけを実行し、状態の取得、ロックの取得と解放、差分の確認ができることを確かめる。本番は別の承認を得て同じ手順で進める。
4. 失敗した場合は自動実行を止め、管理者が変更途中の IAM 設定と状態のバージョンを確認する。権限不足は CloudTrail の拒否記録で対象の操作とリソースを特定する。必要な権限だけを追加する PR を作り、管理者が再確認してから適用する。管理者権限を自動で付け直さない。

下層ページ用の関数の作成・更新・公開、IAM 設定、OIDC の証明書情報、配信の ID、ホストゾーンの ID が変わる場合も管理者の作業が必要になる。S3 の状態ファイルの保存先を変更するときは、両環境の `backend.tf` とテンプレートの指定を照合する。

## 変更の監視

- 配備のたびに、担当者は GitHub Actions の承認者・対象コミット・実行時刻と、[CloudTrail のイベント履歴](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/view-cloudtrail-events.html)の実行者・時刻・対象を照合する。東京と米国東部（バージニア北部）を確認し、STS が別リージョンの場合はその履歴も見る。
- `AssumeRoleWithWebIdentity`、`PutRolePolicy`、`AttachRolePolicy`、`UpdateAssumeRolePolicy`、`PutBucketPolicy`、`UpdateDistribution`、`ChangeResourceRecordSets` と権限拒否を確認する。承認のない変更があれば配備を停止し、管理者に連絡して対象ロールのセッションを失効させる。記録を保存し、公開先と状態ファイルの変更を調べる。
- イベント履歴は過去 90 日の管理操作を対象とする。S3 オブジェクトの読み書きや閲覧者の通信、自動通知はこの手順の対象外。追加のログや通知を有効にする際は、保管期間と費用を見積もって承認を得る。

### 保存済みの記録から確認対象を絞る

CloudTrail のログ（Records）または AWS CLI の lookup-events で取得済みの JSON（Events）を使う。記録はリポジトリの外で管理する。

```sh
python3 scripts/review_cloudtrail.py < "$HOME/cloudtrail.json"
```

指定した種類の変更、認証、権限拒否を件数だけ表示する。終了コード 1 は確認対象あり、0 は対象なし、2 は入力形式の誤りや未取得のページがある場合を表す。権限拒否と操作の種類は重複して集計する。通常の配備も対象に含むため、結果を承認記録と照合する。集計はアカウント全体が対象で、検出対象の一覧は[スクリプト](../scripts/review_cloudtrail.py)で確認できる。対象がない場合でも監査記録の完全性までは保証しない。

## AWS に接続しない検証

Terraform 1.10.3 と Python 3 を使う。リポジトリのルートで実行する。初回はプロバイダーの取得に通信が必要になる。

```sh
terraform fmt -check -recursive terraform
for environment in dev prod; do
  terraform -chdir="terraform/$environment" init -backend=false
  terraform -chdir="terraform/$environment" validate
done
terraform -chdir=terraform/modules/s3_cloudfront init -backend=false
python3 tests/test_terraform_permissions.py
python3 tests/test_cloudtrail.py
```

テストは AWS と TLS を模擬し、Terraform が生成するポリシーを調べる。開発用の証明書だけ先に模擬作成するため、対象指定に関する警告が出ることがある。実際のアカウントでの実効権限や、すべての更新に必要な権限が揃っているかは、切り替え時に別途確認する。

参考資料は [Terraform の S3 バックエンド](https://developer.hashicorp.com/terraform/language/backend/s3)、[CloudFront の操作と対象リソース](https://docs.aws.amazon.com/service-authorization/latest/reference/list_cloudfront.html)。

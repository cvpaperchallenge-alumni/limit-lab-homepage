# CloudFront と S3 の保護と確認手順

開発・本番のサイトと資料配信用 CDN は、共通の [Terraform モジュール](../terraform/modules/s3_cloudfront/) を使います。

## 配信の設定

- 独自ドメインでは TLS 1.2 以上を使います。HTTP は HTTPS に転送します。HSTS の有効期間は 1 年で、他のサブドメインには適用しません。CloudFront の既定の証明書だけを使う構成では、AWS が定める既定の TLS 設定が適用されます。
- ファイルの種類をブラウザーが推測する動作を無効にします。ファイルを公開する際は、拡張子に対応する Content-Type を確認します。
- 外部サイトへ送る参照元情報を制限し、カメラ・マイク・位置情報の利用を禁止します。
- Content Security Policy でページの基準 URL を同じ配信元に限定します。サイトをフレーム内に表示することは禁止します。CDN の公開資料は、研究会のページなどへ引き続き埋め込めます。Next.js と Google Analytics のスクリプトの読み込み元は制限していません。

## 下層ページを直接開くとき

CloudFront の[デフォルトルートオブジェクト](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DefaultRootObject.html)はサイトのルートにだけ適用されます。Next.js は下層ページもディレクトリごとに `index.html` として出力します。開発・本番のサイトでは、[CloudFront 関数](../terraform/modules/s3_cloudfront/directory-index.js)がリクエストを受けたときに次のようにパスを変換します。

| ブラウザーのパス | S3 から取得するファイル |
| --- | --- |
| `/publications/` | `publications/index.html` |
| `/events-reports/` | `events-reports/index.html` |
| `/contact/` | `contact/index.html` |

末尾のスラッシュを省略しても同じページが開きます。アドレス欄の URL とクエリは変わりません。資料用 CDN、画像や JavaScript、未知のパスには変換を行いません。ページを追加したら関数の対象にも追加し、リポジトリのルートで以下を実行してください。

```bash
npm run build
node --test tests/directory-index.test.mjs
```

このテストはビルド済みの各ページについて、変換後のパスが対応する HTML と一致するかを確認します。関数はサイトの静的ファイルを含むリクエストごとに実行されます。適用前に[料金](https://aws.amazon.com/cloudfront/pricing/)と利用量を確認してください。

開発環境に反映する許可を得た後、配信の更新完了を待ち、上表の URL を直接開いて再読み込みします。正しいページの見出しが表示されることを確認します。次の例では各 URL の応答が 200 になることを確認できます。

```bash
for page in publications events-reports contact; do
  for suffix in / /index.html; do
    curl -sS -o /dev/null -w '%{http_code} %{url_effective}\n' "https://dev.limitlab.xyz/$page$suffix"
  done
done
```

## ファイルの保護と復元

S3 のパブリックアクセスを禁止し、対象の CloudFront から署名付きリクエストで読み取ります。AWS サービス間の通信を除き、暗号化されていない S3 接続は拒否します。

開発・本番とも、サイトと CDN のバケットでは旧版の保管費用を抑えるため、Terraform から S3 バージョニングを有効にしません。すでに有効な設定を停止する操作も行いません。Terraform の状態ファイル用バケットでは引き続き版を保管します。

上書きや削除の後、S3 から以前のファイルを復元できない場合があります。サイトは承認済みのコミットから再ビルドします。CDN は[版を含むファイル名](cdn_url_design.md)の資料や保管してある原本を残し、復旧の承認後に最新版を作り直します。最新版と版を含むファイルは別々に保存され、両方に保管費用がかかります。

Terraform は管理中のバケットを削除・置換する計画を拒否します。リソース定義自体の削除や、AWS 側での直接操作までは防げません。

## ローカルでの検証

リポジトリのルートから Terraform 1.10.3 を使います。テストは AWS プロバイダーを模擬し、実際のリソースは操作しません。

```bash
cd terraform/modules/s3_cloudfront
terraform init -backend=false
terraform validate
terraform test
terraform graph | grep 'aws_cloudfront_distribution.s3_distribution" -> "aws_cloudfront_response_headers_policy.security'
```

テストはサイトと CDN の設定、S3 の公開防止、バケットポリシーのテンプレートを検証します。最後のコマンドで、配信設定がヘッダーのポリシーを参照することを確認します。

## 適用前後に確認すること

適用は別途承認が必要です。適用前に、バケットと配信設定に予期しない削除や置換がないこと、公開防止が維持され、版管理の追加や変更がないことを確認します。承認後に開発環境へ適用したら、ヘッダー、サイトの表示、Google Analytics、公開資料の表示と埋め込みを確認してから本番適用を判断します。

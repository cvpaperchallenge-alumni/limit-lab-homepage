# ワークショップのサブドメイン

[本番用の Terraform](../terraform/prod/main.tf) で、既存の `limitlab.xyz` のホストゾーンにワークショップごとの CNAME を定義します。各サイトの内容と GitHub Pages の設定は、サイトごとのリポジトリで管理します。

| CVPR 2027 のワークショップ | サブドメイン | CNAME の参照先 | TTL |
| --- | --- | --- | --- |
| VGI | `cvpr2027-vgi-workshop.limitlab.xyz` | `cvpaperchallenge.github.io.` | 300 秒 |
| PEARL | `cvpr2027-pearl-workshop.limitlab.xyz` | `cvpaperchallenge.github.io.` | 300 秒 |

## 公開の順序

1. 各サイトの GitHub Pages の公開元と所有者を確認します。参照先には所有者の GitHub Pages ドメインを使います。所有者が異なる場合は、過去のワークショップの参照先を変えずに、新しいレコードだけを見直します。
2. [GitHub のカスタムドメイン設定手順](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)に従い、所有権を確認し、各リポジトリの Settings → Pages → Custom domain に対応するサブドメインを登録します。第三者にドメインを使われるのを防ぐため、DNS の反映より先に行います。
3. [本番の Terraform 実行手順](./terraform-permissions.md)に沿って、開発用の DNS 委任情報を維持したまま計画を確認します。新しい CNAME 2 件の追加だけで、既存レコードの変更や削除がないことを確認し、承認後に適用します。
4. DNS の反映後に各サイトの CNAME と証明書を確認します。GitHub Pages で HTTPS を強制し、両方の URL をブラウザーで開いて、それぞれのワークショップ名が表示されることを確認します。

## AWS に接続しない検査

Terraform 1.10.3 と Python 3 を使い、リポジトリのルートで実行します。初期化時に必要なプロバイダーを取得します。

```sh
terraform -chdir=terraform/prod init -backend=false -lockfile=readonly
terraform -chdir=terraform/prod validate
python3 -B tests/test_workshop_domains.py
```

テストは模擬環境で、各ドメインのレコードが 1 件ずつあり、ホストゾーン、種類、参照先、TTL が表と一致することを確認します。公開 DNS や GitHub Pages の設定は検査しません。

# フロントエンドの Node.js 環境

[Node.js 24.24.0 LTS のセキュリティ更新](https://nodejs.org/en/blog/release/v24.24.0)には
HTTP/2 や TLS の修正が含まれる。ローカルでは `.node-version` と同じ版を選び、
`node --version` で確認してから[依存関係を検証する](DEPENDENCY_SECURITY.md)。

CI は `.node-version` を読み込む。Node.js を更新するときは Dockerfile の公式イメージと
ダイジェスト、`package.json` の `engines`、ロックファイル、検査用のスクリプトも更新する。
`npm run test:security` は実行中の Node.js とインストール済み Next.js の版、
Brotli で圧縮したデータが元に戻ることを確認する。

## コンテナの確認

リポジトリのルートで次のコマンドを実行する。
Docker にはビルドに必要なファイルだけを渡す。実行中のコンテナは変更しない。

```sh
image="limit-lab-frontend:check-$(date +%s)"
tar -cf - environments/Dockerfile package.json package-lock.json |
  docker build -t "$image" -f environments/Dockerfile \
    --build-arg USER_NAME=review --build-arg GROUP_NAME=review \
    --build-arg PROJECT_NAME=limit --build-arg SERVICE_NAME=frontend \
    --build-arg RUN_NPM_INSTALL_AT_BUILD_TIME=true -
sh environments/check-frontend-security.sh "$image"
```

この検査では Node.js の最低版、Brotli の動作、Debian の libbrotli1 の最低版、
CA 証明書の有無を確認する。新しいイメージを作っても既存コンテナの環境は変わらない。

## 開発用の接続先

Docker Compose で開発サーバーを起動したときは、同じパソコンから
`http://127.0.0.1:3000` を開く。ホストの外部向けアドレスにはポートを公開しない。
リポジトリのルートで `sh environments/check-dev-port.sh` を実行すると、
コンテナを起動せずに Docker Compose が読み込む公開先とポートを確認できる。

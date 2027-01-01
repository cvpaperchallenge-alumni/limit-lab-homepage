# フロントエンドの依存関係と監査

[Node.js の準備](FRONTEND_SECURITY.md)を済ませ、リポジトリのルートで実行する。
`npm ci` は既存の `node_modules` を削除するため、検証用の作業ツリーを使う。

```sh
npm ci
npm run test:security
npm audit --audit-level=low
npm audit --omit=dev
npm ls --all
npm run format-check
npm run lint-check
npm run build
npx --no-install tsc --noEmit
```

CI は開発用のパッケージも監査する。インストール前に調べる場合は
`npm audit --package-lock-only --audit-level=low` を使う。
通信エラーが出た場合は監査が完了していない。
ビルドでは Google Fonts への接続が必要になる。画像の型定義が生成されてから型を検査する。

## 依存関係を更新するとき

- Next.js と `eslint-config-next`、`@next/eslint-plugin-next` は 15.5.31 にそろえる。
  サイトは静的ファイルとして出力し、画像の最適化を無効にしている。
  Next.js サーバーを稼働させる場合は、改めてサーバー側の影響を確認する。
- `typescript-eslint` 8.79.0 が要求する範囲で minimatch 11.0.33 を使用する。
  ESLint の別の依存先では 3 系を使う。全体に一律の版を強制しない。
- `package.json` の `overrides` で Next.js が使う PostCSS を 8.5.31 に、
  Tailwind CSS と postcss-nested が使う postcss-selector-parser を 7.1.8 に固定する。
  上流で修正版を使えるようになったら指定を外し、生成した CSS を確認する。
- `npm ls --all` で固定した版とインストールされた版が一致するか調べる。
  今回は cross-spawn 7.1.2、js-yaml 4.3.3、semver 6.3.2 と 7.8.6 を使用する。
  更新前後で `package-lock.json` の差分と監査の結果を確認する。

監査の件数は間接的な依存を含むパッケージ数を表す。
0 件でも、OS のライブラリや未登録の脆弱性は別途確認が必要になる。

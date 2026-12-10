# Plugins Kestra 1.1 (image `v1.1-no-plugins`)

Les JAR ne sont **pas** versionnés. Téléchargez les versions compatibles Kestra 1.1.x :

```powershell
$base = "https://repo1.maven.org/maven2/io/kestra/plugin"
$arts = @(
  @{n="plugin-gcp"; v="1.1.2"},
  @{n="plugin-script"; v="1.1.4"},
  @{n="plugin-script-python"; v="1.1.4"},
  @{n="plugin-dbt"; v="1.1.3"}
)
New-Item -ItemType Directory -Force -Path .\kestra-plugins | Out-Null
foreach ($a in $arts) {
  $url = "$base/$($a.n)/$($a.v)/$($a.n)-$($a.v).jar"
  curl.exe -L -o ".\kestra-plugins\$($a.n)-$($a.v).jar" $url
}
```

Puis redémarrez : `docker compose up -d`.

> N'utilisez pas `LATEST` : Maven résout alors des plugins 2.x incompatibles avec Kestra 1.1.

# litehtml und gumbo

Gestaltete HTML-Mails (dms-registry #144) setzt das Paket mit [litehtml](https://github.com/litehtml/litehtml), einem
HTML- und CSS-Setzer ohne Browser, in der Version 0.9 (Commit `6ca1ab0419e770e6d35a1ef690238773a1dafcee`).
`code/bauen.sh` holt genau diesen Commit, prüft ihn und übersetzt ihn unverändert nach WebAssembly (ohne Threads,
ohne Ausnahmen).

- **litehtml:** BSD 3-Clause, Text in `litehtml-bsd3.txt`.
- **gumbo** (HTML-Leser von Google, im Quellbaum von litehtml unter `src/gumbo/`): Apache License 2.0 (den
  vollständigen Text enthält `LICENSE` im Paketordner).

      Copyright 2010 Google Inc.
      Licensed under the Apache License, Version 2.0 (the "License");
      you may not use this file except in compliance with the License.
      You may obtain a copy of the License at http://www.apache.org/licenses/LICENSE-2.0
      Unless required by applicable law or agreed to in writing, software
      distributed under the License is distributed on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
      See the License for the specific language governing permissions and
      limitations under the License.

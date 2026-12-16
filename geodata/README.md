# Bases geográficas offline

Usadas pela linha do tempo com mapa (`scripts/timeline_map.py`) para posicionar os lugares e desenhar o mapa sem consulta externa. São dados públicos, sem informação de nenhuma família.

| Arquivo | Conteúdo | Origem e licença |
| --- | --- | --- |
| `brazil-municipalities.json` | 5.570 municípios: código IBGE, nome, UF e coordenadas da sede | IBGE, compilado em [kelvins/municipios-brasileiros](https://github.com/kelvins/municipios-brasileiros) (MIT) |
| `brazil-states.json` | Contornos das UFs e coordenadas de referência de cada estado | Contornos: [API de malhas do IBGE](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3), qualidade mínima. Coordenadas: kelvins/municipios-brasileiros (MIT) |
| `countries.json` | Contornos dos países, nomes em português e ponto de rótulo | [Natural Earth](https://www.naturalearthdata.com/) 1:110m Admin 0 Countries, domínio público |

As coordenadas foram arredondadas a 4 casas decimais nos municípios, 3 nos estados e 2 nos países. A sede do município é a posição atual e não representa a localidade histórica de um distrito ou de uma fazenda.

Para atualizar, baixe as mesmas fontes, gere os arquivos no mesmo formato e rode `npm test`.

"""Index both recipe families, including nested authoring folders."""
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
res=root/'src/main/resources'
language=json.loads((res/'assets/noctis/lang/en_us.json').read_text(encoding='utf8'))
def label(item):
    key=item.split(':')[-1]
    return language.get('item.noctis.'+key,language.get('block.noctis.'+key,key.replace('_',' ').title())) if item.startswith('noctis:') else key.replace('_',' ').title()
rows=[]
for p in sorted((res/'data/noctis/recipe').rglob('*.json')):
    recipe=json.loads(p.read_text(encoding='utf8'))
    result=recipe['result']
    if 'pattern' in recipe:
        grid=' / '.join(row.replace(' ','.') for row in recipe['pattern'])
        detail=f'`{grid}` '+', '.join(k+' = '+label(v) for k,v in recipe['key'].items())
    elif 'ingredients' in recipe:
        detail=' + '.join(map(label,recipe['ingredients']))
    elif 'base' in recipe:
        detail='Smithing: '+' + '.join(label(recipe[k]) for k in ('template','base','addition') if k in recipe)
    else:
        detail=recipe['type'].split(':')[1].title()+': '+label(recipe['ingredient'])
    rows.append(f"| {label(result['id'])} × {result.get('count',1)} | {detail} |")
(root/'docs/RECIPES.md').write_text(f"# Noctis crafting index\n\n{len(rows)} recipes. Slashes separate grid rows and dots mark empty slots. Other recipes are shapeless.\n\n| Result | Ingredients |\n|---|---|\n"+'\n'.join(sorted(rows))+'\n',encoding='utf8')


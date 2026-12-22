"""Core scenes: the generated quest families' offers and turn-ins, written by hand where the choice matters."""
from dialogue_lib import S, N, O, T

CAST = {'well_witness': ('A Woman from the Well', 'none', 'saw a face change at the well and has not slept since')}
SCENES = []

# ------------------------------------------------------------------ Hunt: a Nemesis is bleeding a faction


# ------------------------------------------------------------------ Succession: a seat is empty

# ------------------------------------------------------------------ Amends: you are hated, you want to be forgiven

# ------------------------------------------------------------------ Masquerade: someone saw
SCENES.append(S('masquerade_witness', 'well_witness', {
    'start': N(T(('You. You were at the well last night. I saw what you did. I saw your face change. What are you?',
                  'Você. Estava no poço ontem à noite. Eu vi o que fez. Vi o seu rosto mudar. O que você é?')), [
        O(T(('Deny it. Call it a trick of the light.', 'Negar. Dizer que foi um truque da luz.')), 'deny'),
        O(T(('Tell anyone, and I will know.', 'Se contar a alguém, eu saberei.')), 'threat', do=['conscience:+1', 'ripple:3d:witness_talks'], weight='major'),
        O(T(('Silence. Silence for good.', 'Silêncio. Silêncio para sempre.')), 'kill', weight='defining',
          confirm=T(('This is murder, and the Masquerade will not forgive the next one. This cannot be undone.',
                     'Isto é assassinato, e a Máscara não perdoará o próximo. Isso não pode ser desfeito.')),
          do=['conscience:+2', 'flag:murdered_witness']),
        O(T(('Come with me. I will explain.', 'Venha comigo. Eu explico.')), 'explain', do=['conscience:-1', 'flag:told_truth'], weight='major'),
    ]),
    'deny': N(T(('A trick of the light. Then say it plainly: what did I see?', 'Um truque da luz. Então diga com todas as letras: o que eu vi?')), [
        O(T(('You were mistaken. It was the lantern.', 'Você se enganou. Era o lampião.')), 'lie', do=['flag:lied_witness']),
        O(T(('[Dominate] You saw nothing.', '[Dominar] Você não viu nada.')), 'dominate', if_=['art:dominate'], show=True,
          why=T(('[Dominate] you need the art', '[Dominar] você precisa da arte')), do=['flag:dominated_witness', 'conscience:+1'], weight='major'),
        O(T(('Never mind. Forget I spoke.', 'Deixa para lá. Esqueça que falei.')), 'start'),
    ]),
    'lie': N(T(('The lantern. Yes. Yes, of course. The lantern. I will not say anything. Please do not look at me like that.',
                'O lampião. Sim. Sim, claro. O lampião. Não vou dizer nada. Por favor, não me olhe assim.')), end=True),
    'dominate': N(T(('I... saw nothing. The well. The well was dry. Nothing happened. Excuse me, I forgot what I came for.',
                     'Eu... não vi nada. O poço. O poço estava seco. Nada aconteceu. Com licença, esqueci o que vim fazer.')), end=True),
    'threat': N(T(('I understand. I understand. Please. I have children.',
                   'Entendo. Entendo. Por favor. Tenho filhos.')), end=True),
    'kill': N(T(('No, wait, you do not have to, I will not-', 'Não, espere, você não precisa, eu não vou-')), end=True),
    'explain': N(T(('So it is true. The old stories. Then you are not what I feared, only what I was warned of. Tell me, and I will keep it, if you swear I can trust you.',
                    'Então é verdade. As histórias antigas. Então você não é o que eu temia, apenas o que me avisaram. Conte, e eu guardo, se você jurar que posso confiar.')), end=True),
}, tags=['kind:story', 'trigger:story', 'wired:story', 'masquerade', 'char:well_witness', 'faction:vesper', 'where:town', 'needs:pact:vampire', 'needs:level>=4']))

# ------------------------------------------------------------------ Funeral: a quiet rite

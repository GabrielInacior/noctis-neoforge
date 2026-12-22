# Title screen

Gehena's blood moon over a gothic castle, with the Noctis wordmark. Code: `TitleScene.java`. Art: `tools/title_art.py`.

![Title at 1920x1080](gallery/title-1920x1080.png)

## How it hooks in

- `ScreenEvent.Render.Pre` draws the scene on any screen while no world is loaded, once per frame. It sits under the widgets, so vanilla and modded buttons work as before, and under the blur submenus lay over their background. The pause menu and in-world screens are not touched.
- The cube map behind the scene is not rendered (`Render.Post` clears its render state).
- The yellow splash text is hidden while the scene is on (it crossed the moon and castle) and comes back with `titleScene = false`.
- The wordmark is a `LogoRenderer` put into the vanilla `TitleScreen` through an access transformer. A mod that ships its own title screen class keeps its own logo.
- Config `titleScene` (common, default true) turns it off without a restart. Accessibility's "Hide Lightning Flashes" stops the lightning.
- Loading screens without a world get the same backdrop through the same hook (not captured). The pause backdrop was left alone: it shows the world.

## Layout

Art space is 896 x 372; a 16:9 window shows the middle 640 x 360. The scene covers the framebuffer (`max(height / 360, width / 880)`, nearest sampling), independent of GUI scale, so it is never stretched. At sizes that are not a whole multiple of 360 (854x480 is 1.33x) some art pixels are one screen pixel wider than others.

Back to front: sky and stars, halo, moon, two cloud strips, lightning bolt, mountains and valley hamlets, mist, castle with the culvert, bats, causeway, window light, mist, forest, western cliff. Embers and ash go on top. Mouse parallax runs from 1 art pixel (moon) to 8 (foreground).

The castle sits right of centre against the moon because the button column covers the middle 45 percent of the screen at the usual GUI scales. A centred castle and a castle on the left were mocked and rejected: the first hides behind the buttons, the second loses the silhouette against the moon.

## Cost

16 PNGs and `scene.json`: about 260 KB on disk, 6.3 MB as decoded RGBA in video memory. Building the scene takes about 0.2 to 0.3 ms of CPU a frame (development client, one machine); GPU time was not measured.

## Music

The title already played `music.menu` (config `menuMusic`, on the Music slider). It was not changed.

## Captures

[854x480](gallery/title-854x480.png), [1280x720](gallery/title-1280x720.png), [2560x1080](gallery/title-2560x1080.png), [lightning](gallery/title-lightning.png), [Options](gallery/title-options.png).

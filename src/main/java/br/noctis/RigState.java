package br.noctis;

import net.minecraft.client.renderer.entity.state.HumanoidRenderState;

/** Render state for anything drawn from a Noctis rig: bosses, fiends and denizens. */
class RigState extends HumanoidRenderState {
  String rig = "nightwing3";
  /** A composed body that stands in for the rig (a Nemesis, a story voice); null for everything else. */
  PactModel own;
}

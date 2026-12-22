package br.noctis;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.client.Minecraft;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import net.neoforged.neoforge.client.network.event.RegisterClientPayloadHandlersEvent;

/**
 * What the client knows for the Atlas (docs/ATLAS.md): the last {@link AtlasNet.State} and the list of discovered places, and the three
 * payload handlers. Plain statics written on the client thread and read on the render thread, as the rest of the mod's client state.
 */
@EventBusSubscriber(modid = "noctis", value = Dist.CLIENT)
final class AtlasClient {
  private AtlasClient() {}

  static volatile AtlasNet.State state = AtlasNet.State.none();

  /** Quest titles carry {slot} markers that only the client can fill, after translating (the same as the tracker does). */
  private static AtlasNet.State filled(AtlasNet.State st) {
    var titles = new java.util.HashMap<String, net.minecraft.network.chat.Component>();
    var quests = st.quests().stream().map(q -> {
      var title = q.title().getString();
      if (title.indexOf('{') < 0) return q;
      var done = net.minecraft.network.chat.Component.literal(TextFill.fill(q.title(), q.slots()));
      titles.put(q.id(), done);
      return new AtlasNet.Info(q.id(), q.group(), done, q.sub(), q.ready(), q.slots());
    }).toList();
    if (titles.isEmpty()) return st;
    var points = st.points().stream().map(p -> {
      var done = titles.get(p.id());
      return done == null ? p : new Waypoints.Point(p.type(), p.icon(), p.dim(), p.x(), p.y(), p.z(), p.color(), p.radius(), p.age(), p.owner(), p.group(), p.id(), done, p.sub());
    }).toList();
    return new AtlasNet.State(st.follows(), quests, st.tracked(), points);
  }
  /** The discovered places: packed keys (see {@link Atlas#pack}) and the faction that holds each plus one. Replaced whole, never edited in place by the reader. */
  static volatile long[] siteKeys = new long[0];
  static volatile byte[] siteOwner = new byte[0];
  /** How each discovered structure stands, parallel to {@link #siteKeys} (see {@link MiniPose}). */
  static volatile int[] sitePose = new int[0];
  /** Bumped whenever the places or the state change, so the compass and the map rebuild what they derived from them. */
  static volatile int version;
  /** Bumped when the list of discovered places changes (the merged list is built again only then). */
  static volatile int sitesVersion;
  /** The player's own waypoints, replaced whole whenever the server sends the list. */
  static volatile java.util.List<Marks.Mark> marks = java.util.List.of();
  /** The last discovery announced: the line is drawn for a few seconds. */
  static volatile long foundKey;
  static volatile int foundOwner;
  static volatile long foundAt = Long.MIN_VALUE;
  static final int FOUND_TICKS = 100;

  @SubscribeEvent
  static void handlers(RegisterClientPayloadHandlersEvent e) {
    e.register(AtlasNet.State.TYPE, (msg, ctx) -> {
      state = filled(msg);
      version++;
    });
    e.register(AtlasNet.Sites.TYPE, (msg, ctx) -> sites(msg));
    e.register(AtlasNet.Found.TYPE, (msg, ctx) -> found(msg));
    e.register(AtlasNet.MarkList.TYPE, (msg, ctx) -> {
      marks = msg.marks();
      version++;
    });
  }

  @SubscribeEvent
  static void out(ClientPlayerNetworkEvent.LoggingOut e) {
    state = AtlasNet.State.none();
    siteKeys = new long[0];
    siteOwner = new byte[0];
    sitePose = new int[0];
    sitesVersion++;
    marks = java.util.List.of();
    foundAt = Long.MIN_VALUE;
    version++;
  }

  static void sites(AtlasNet.Sites msg) {
    if (msg.full()) {
      siteKeys = msg.keys();
      siteOwner = msg.owners();
      sitePose = java.util.Arrays.copyOf(msg.poses(), msg.keys().length);
    } else {
      long[] keys = siteKeys;
      byte[] owners = siteOwner;
      int[] poses = java.util.Arrays.copyOf(sitePose, keys.length);
      var np = new ArrayList<Integer>();
      var nk = new ArrayList<Long>();
      var no = new ArrayList<Byte>();
      for (int i = 0; i < msg.keys().length; i++) {
        long k = msg.keys()[i];
        boolean known = false;
        for (int j = 0; j < keys.length; j++)
          if (keys[j] == k) {
            owners[j] = msg.owners()[i];
            if (i < msg.poses().length) poses[j] = msg.poses()[i];
            known = true;
          }
        if (!known) {
          nk.add(k);
          no.add(msg.owners()[i]);
          np.add(i < msg.poses().length ? msg.poses()[i] : 0);
        }
      }
      sitePose = poses;
      if (!nk.isEmpty()) {
        long[] k2 = java.util.Arrays.copyOf(keys, keys.length + nk.size());
        byte[] o2 = java.util.Arrays.copyOf(owners, owners.length + no.size());
        int[] p2 = java.util.Arrays.copyOf(poses, poses.length + np.size());
        for (int i = 0; i < nk.size(); i++) {
          k2[keys.length + i] = nk.get(i);
          o2[owners.length + i] = no.get(i);
          p2[poses.length + i] = np.get(i);
        }
        sitePose = p2;
        siteKeys = k2;
        siteOwner = o2;
      }
    }
    sitesVersion++;
    version++;
  }

  static void found(AtlasNet.Found msg) {
    var mc = Minecraft.getInstance();
    foundKey = msg.key();
    foundOwner = msg.owner();
    foundAt = mc.level == null ? Long.MIN_VALUE : mc.level.getGameTime();
    DialogueClient.sound("journal.ink", .5f, .85f);
  }

  // ------------------------------------------------------------------ the merged places

  private static AtlasPlaces.View merged = AtlasPlaces.View.NONE;
  private static long mergedStamp = -1;

  /** Changes (and only grows) whenever the state, the waypoints, the places or the registry of names change: what the compass and the map compare to know they must read again. */
  static int rev() {
    return version + PlaceNet.version * 1_000_003;
  }

  private static long placesStamp() {
    return (long) sitesVersion << 24 ^ PlaceNet.version;
  }

  /**
   * The discovered places, the atlas list and the registry of names merged into one (see {@link AtlasPlaces}). Built again only when
   * the places or the names changed; every other call returns the same object. Client main thread.
   */
  static AtlasPlaces.View places() {
    long s = placesStamp();
    if (s != mergedStamp) {
      merged = AtlasPlaces.merge(siteKeys, siteOwner, sitePose, PlaceNet.places());
      mergedStamp = s;
    }
    return merged;
  }

  // ------------------------------------------------------------------ reads

  static boolean followed(String id) {
    return state.follows().contains(id);
  }

  /** The group ordinal ({@link Atlas.Group}) of a live quest, or -1 when the server did not list it. */
  static int group(String id) {
    for (var q : state.quests()) if (q.id().equals(id)) return q.group();
    return -1;
  }

  static List<String> follows() {
    return state.follows();
  }

  static void ask(AtlasNet.Act act) {
    ClientPacketDistributor.sendToServer(act);
  }

  static void ask(AtlasNet.MarkAct act) {
    ClientPacketDistributor.sendToServer(act);
  }
}

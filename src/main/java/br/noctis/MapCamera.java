package br.noctis;

import java.util.function.IntBinaryOperator;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.joml.Vector4f;

/**
 * The camera of the world map: an orbit around a point on the ground, or a straight top-down view that can turn (the flat mode). Pure
 * arithmetic on JOML matrices with scratch objects, so the map screen can project markers and cast the mouse ray every frame without allocating, and
 * the tests can check it. World space has x east, z south, y up; the picture stretches heights by {@link MapMesh#EXAGGERATION}.
 */
final class MapCamera {
  /** Where the camera looks (the ground point), the heading in degrees clockwise from north (0 looks north, 90 east), the tilt from the horizon (90 is straight down) and the distance. */
  double x, z, ground = 64;
  float yaw, pitch = 52f, dist = 420f;
  /** Vertical field of view in degrees and the size of the picture in pixels. */
  float fov = 50f;
  int width = 854, height = 480;
  /** The flat mode: top-down, orthographic, {@code dist} sets the scale. */
  boolean flat;
  /** How much heights are stretched: the column relief exaggerates them, real blocks keep their shape. */
  float ex = MapMesh.EXAGGERATION;

  static final float MIN_DIST = 40f, MAX_DIST = 2600f, MIN_PITCH = 18f, MAX_PITCH = 90f;

  private final Matrix4f proj = new Matrix4f(), view = new Matrix4f(), vp = new Matrix4f(), inv = new Matrix4f(), model = new Matrix4f();
  private final Vector3f eye = new Vector3f(), centre = new Vector3f(), up = new Vector3f(0, 1, 0);
  private final Vector4f tmp = new Vector4f();
  private boolean dirty = true;

  void touch() {
    dirty = true;
  }

  void clamp() {
    dist = Math.clamp(dist, MIN_DIST, MAX_DIST);
    pitch = Math.clamp(pitch, MIN_PITCH, MAX_PITCH);
    yaw = yaw % 360f;
  }

  float near() {
    return Math.max(1f, dist * 0.06f);
  }

  float far() {
    return dist * 5f + 1500f;
  }

  /** Recomputes the matrices after a change. Call before projecting. */
  void update() {
    if (!dirty) return;
    dirty = false;
    clamp();
    float yr = (float) Math.toRadians(yaw), pr = (float) Math.toRadians(flat ? 90f : pitch);
    centre.set((float) x, (float) (ground * ex), (float) z);
    // the heading is clockwise from north: 0 looks north (-z), 90 east. The eye stands behind the target and above it.
    float sin = (float) Math.sin(yr), cos = (float) Math.cos(yr);
    float horiz = (float) Math.cos(pr) * dist, vert = (float) Math.sin(pr) * dist;
    eye.set(centre.x - sin * horiz, centre.y + vert, centre.z + cos * horiz);
    // straight down, the screen's up is the way the view heads, so the picture still turns
    if (pr > 1.5600f) up.set(sin, 0, -cos);
    else up.set(0, 1, 0);
    view.setLookAt(eye, centre, up);
    float aspect = (float) width / height;
    if (flat) {
      float half = dist * 0.6f;
      proj.setOrtho(-half * aspect, half * aspect, -half, half, -far(), far());
    } else proj.setPerspective((float) Math.toRadians(fov), aspect, near(), far());
    model.identity().scale(1f, ex, 1f);
    // projection and picking work in the stretched space (heights times the exaggeration); only the mesh, which holds raw heights, takes the model matrix
    vp.set(proj).mul(view);
    inv.set(vp).invert();
  }

  /** The matrix that takes a point of the stretched space (x, height times the exaggeration, z) to clip space: projection and view. Used to cull tiles and to project markers. */
  Matrix4f viewProjection() {
    update();
    return vp;
  }

  /** The matrix that takes a vertex of the mesh to eye space (what the draw gives the vertex shader as the model view). */
  Matrix4f modelView(Matrix4f out) {
    update();
    return out.set(view).mul(model);
  }

  Matrix4f projection() {
    update();
    return proj;
  }

  Vector3f eye() {
    update();
    return eye;
  }

  /** Projects a world point to the screen. Returns false when it is behind the camera. {@code out} gets the pixel x and y (y down) and the depth in 0 to 1. */
  boolean project(double wx, double wy, double wz, float[] out) {
    update();
    tmp.set((float) wx, (float) wy, (float) wz, 1f).mul(vp);
    if (tmp.w <= 0.0001f) return false;
    float nx = tmp.x / tmp.w, ny = tmp.y / tmp.w;
    out[0] = (nx * 0.5f + 0.5f) * width;
    out[1] = (1f - (ny * 0.5f + 0.5f)) * height;
    out[2] = tmp.z / tmp.w * 0.5f + 0.5f;
    return nx > -1.5f && nx < 1.5f && ny > -1.5f && ny < 1.5f;
  }

  private final Vector3f rayO = new Vector3f(), rayD = new Vector3f();

  /**
   * The ground point under pixel ({@code px}, {@code py}): the ray from the camera marched against the height field. {@code heightAt} gives the
   * ground height in blocks at a lattice cell (0 for the unexplored). Returns false when the ray never meets the ground within the far plane;
   * {@code out} gets the world x, y and z.
   */
  boolean pick(float px, float py, IntBinaryOperator heightAt, double[] out) {
    update();
    float nx = px / width * 2f - 1f, ny = 1f - py / height * 2f;
    tmp.set(nx, ny, -1f, 1f).mul(inv);
    rayO.set(tmp.x / tmp.w, tmp.y / tmp.w, tmp.z / tmp.w);
    tmp.set(nx, ny, 1f, 1f).mul(inv);
    rayD.set(tmp.x / tmp.w - rayO.x, tmp.y / tmp.w - rayO.y, tmp.z / tmp.w - rayO.z);
    float len = rayD.length();
    if (len < 1e-6f) return false;
    rayD.div(len);
    // the ray is in the stretched space: heights there are ground * ex
    float t = 0, stepLen = Math.max(1.5f, dist * 0.012f), far = far();
    float prevT = 0;
    boolean hit = false;
    for (int i = 0; i < 1600 && t < far; i++) {
      float rx = rayO.x + rayD.x * t, ry = rayO.y + rayD.y * t, rz = rayO.z + rayD.z * t;
      float g = ground(heightAt, rx, rz) * ex;
      float above = ry - g;
      if (above <= 0 && i > 0) {
        // refine between the last two samples by bisection
        float lo = prevT, hi = t;
        for (int k = 0; k < 8; k++) {
          float mid = (lo + hi) * 0.5f;
          float my = rayO.y + rayD.y * mid, gx = rayO.x + rayD.x * mid, gz = rayO.z + rayD.z * mid;
          if (my - ground(heightAt, gx, gz) * ex > 0) lo = mid;
          else hi = mid;
        }
        t = (lo + hi) * 0.5f;
        hit = true;
        break;
      }
      prevT = t;
      // a bigger step when well above the ground
      t += above > stepLen * 6 ? stepLen * 3 : stepLen;
    }
    if (!hit) return false;
    out[0] = rayO.x + rayD.x * t;
    out[2] = rayO.z + rayD.z * t;
    out[1] = ground(heightAt, (float) out[0], (float) out[2]);
    return true;
  }

  private static float ground(IntBinaryOperator heightAt, float x, float z) {
    int lx = Math.floorDiv((int) Math.floor(x), MapSample.STEP), lz = Math.floorDiv((int) Math.floor(z), MapSample.STEP);
    int s = heightAt.applyAsInt(lx, lz);
    return MapSample.known(s) ? MapSample.height(s) : 40f;
  }

  /** Moves the target across the screen plane by a drag of {@code dx}, {@code dy} pixels, so the ground under the cursor follows it. */
  void pan(float dx, float dy) {
    double yr = Math.toRadians(yaw);
    double sin = Math.sin(yr), cos = Math.cos(yr);
    double perPixel = (flat ? dist * 1.2 : dist * 2 * Math.tan(Math.toRadians(fov / 2))) / height;
    double stretch = flat ? 1 : 1 / Math.max(0.35, Math.sin(Math.toRadians(pitch)));
    double right = -dx * perPixel, fwd = dy * perPixel * stretch;
    // screen right is (cos, sin) in (x, z), screen up is (sin, -cos)
    x += right * cos + fwd * sin;
    z += right * sin - fwd * cos;
    touch();
  }
}

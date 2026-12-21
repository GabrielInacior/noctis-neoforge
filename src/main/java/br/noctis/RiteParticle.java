package br.noctis;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.SingleQuadParticle;
import net.minecraft.data.AtlasIds;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.world.phys.Vec3;

/** World-oriented, full-bright inlays. The impact flash is camera-facing. */
final class RiteParticle extends SingleQuadParticle {
 private final boolean impact,field;
 private final float speed;
 private final int duration;
 private static final FacingCameraMode FLOOR=(q,camera,t)->q.rotationX(-(float)Math.PI/2);

 private RiteParticle(ClientLevel world,Vec3 v,SpellCue c,String layer,float radius,int ticks,float speed){
 super(world,v.x,v.y,v.z,Minecraft.getInstance().getAtlasManager().getAtlasOrThrow(AtlasIds.PARTICLES)
 .getSprite(Identifier.fromNamespaceAndPath("noctis","rite_"+c.family()+"_"+layer)));
 impact=layer.equals("spark");field=c.style()==SpellCue.Style.FIELD;
 this.speed=speed;
 lifetime=duration=ticks;
 hasPhysics=false;
 quadSize=radius;
 xd=yd=zd=0;
 setSize(radius*2,.18f);
 }
 static void show(ClientLevel world,SpellCue c,int life){
 var mc=Minecraft.getInstance();
 var setting=mc.options.particles().get();
 if(setting==ParticleStatus.MINIMAL || c.family()>11)return;
 switch(c.style()){
 case BOLT,BEAM,LIGHTNING,CHAIN->{} // drawn by SpellLight itself; the flash at the end is added by RiteParticle.flash
 case ARC,THREAD,SWEEP->{
 Vec3 pos=c.style()==SpellCue.Style.SWEEP?c.end():c.end().lerp(c.start(),.025);
 mc.particleEngine.add(new RiteParticle(world,pos,c,"spark",.66f,8,.08f));
 }
 default->{
 float radius=Math.clamp(c.radius(),.92f,15f);
 int duration=c.style()==SpellCue.Style.FIELD?21:life+3;
 float dir=c.family()%2==0?1:-1;
 Vec3 base=c.start().add(0,.11,0);
 mc.particleEngine.add(new RiteParticle(world,base,c,"circle",radius*1.04f,duration,.018f*dir));
 if(setting==ParticleStatus.ALL)
 mc.particleEngine.add(new RiteParticle(world,base.add(0,.034,0),c,"orbit",radius*.83f,duration,-.084f*dir));
 }
 }
 }
 /** The camera-facing flash of the family at {@code at} (an impact). */
 static void flash(ClientLevel world,SpellCue c,Vec3 at,float radius,int ticks){
 var mc=Minecraft.getInstance();
 if(mc.options.particles().get()==ParticleStatus.MINIMAL || c.family()>11)return;
 mc.particleEngine.add(new RiteParticle(world,at,c,"spark",radius,ticks,.1f));
 }
 @Override public FacingCameraMode getFacingCameraMode(){return impact?FacingCameraMode.LOOKAT_XYZ:FLOOR;}
 @Override protected Layer getLayer(){return Layer.TRANSLUCENT;}
 @Override protected int getLightCoords(float t){return 0xf000f0;}
 @Override public float getQuadSize(float t){
 float u=Math.min(1,(age+t)/duration);
 if(impact)return quadSize*(float)Math.sin(Math.PI*u);
 return quadSize*(field?1:1-(float)Math.pow(1-u,6)*.82f);
 }
 @Override public void tick(){
 super.tick();
 oRoll=roll;
 roll+=speed;
 setAlpha(field?.86f:Math.min(1f,Math.max(0f,(duration-age)*.22f)));
 }
}

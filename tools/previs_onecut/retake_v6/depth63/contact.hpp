// 旋回中の散水と溝。点火後に圧力が行き渡るまでの薄い層を近似する。
// transport.cpp の Noise と ramp の定義後、無名名前空間内で読み込む。
inline float trench(float t,float z,float n,float radial){
    // 溝から吹き出す気体の厚さ。立ち上がりで冷たい蒸気の最上面まで
    // 白熱させず、ノズル同士の間にある高い空間を透過させる。
    float ceiling=.395f+.164f*n;
    return lerp(ramp(radial,3.3f,5.45f)*ramp(z,ceiling+.235f,.071f),1.f,ramp(t,1.84f,4.94f));
}

inline float mixing(V u,float t,float z,float bulk,float ridge){
    float fresh=ramp(t,3.42f,.81f);
    if(fresh<=0.f)return 1.f;
    // 凝結が進む前は軸から上昇する気体のうち渦の折り返しでだけ霧になる。
    // 床の層は蒸気が既に溜まっている。移流座標で裂け目も運ぶ。
    float curl=noise.f(u*V{.54f,1.18f,1.35f});
    float wet=ramp(.36f*bulk+ridge*.76f+curl,.18f,.61f);
    float thin=lerp(.18f,.019f,ramp(z,.1f,1.78f));
    float pressure=ramp(t,1.02f,1.49f);
    return lerp(1.f,thin+.48f*wet,fresh)*lerp(.41f,1.f,pressure);
}

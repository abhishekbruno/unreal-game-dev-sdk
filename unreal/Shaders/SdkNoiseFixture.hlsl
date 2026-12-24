// Bounded integer parity fixture. Host validates Width * Height and UAV capacity.
cbuffer Settings : register(b0)
{
    uint Width;
    uint Height;
    uint Seed;
    uint ElementCount;
};
RWStructuredBuffer<uint> Values : register(u0);

[numthreads(8, 8, 1)]
void MainCS(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= Width || id.y >= Height) return;
    uint capacity, stride;
    Values.GetDimensions(capacity, stride);
    if (Width == 0 || Width > 65536 || Height > 65536 / Width) return;
    uint i = id.y * Width + id.x;
    if (i >= ElementCount || i >= capacity) return;
    uint x = (i ^ Seed) * 0x9e3779b9u;
    x ^= x >> 16;
    x *= 0x85ebca6bu;
    Values[i] = (x ^ (x >> 13)) & 65535;
}

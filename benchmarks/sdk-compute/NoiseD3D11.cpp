// Standalone Windows compute benchmark. Does not open Unreal resources.
#include <d3d11.h>
#include <d3dcompiler.h>
#include <dxgi.h>
#include <wrl/client.h>
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using Microsoft::WRL::ComPtr;
using Clock = std::chrono::steady_clock;
static void Check(HRESULT hr) {
    if (FAILED(hr)) throw std::runtime_error("D3D HRESULT " + std::to_string(static_cast<unsigned>(hr)));
}
static double us(Clock::time_point t) {
    return std::chrono::duration<double,std::micro>(Clock::now()-t).count();
}
template<class T> T Read(ID3D11DeviceContext* context, ID3D11Query* q) {
    T value{};
    const auto deadline = Clock::now() + std::chrono::seconds(2);
    HRESULT hr;
    while ((hr=context->GetData(q,&value,sizeof(value),0))==S_FALSE) {
        if (Clock::now()>=deadline) throw std::runtime_error("timestamp timeout");
        Sleep(0);
    }
    Check(hr);
    return value;
}
static std::uint32_t Value(std::uint32_t i, std::uint32_t seed) {
    auto x=(i^seed)*0x9e3779b9u;
    x^=x>>16;
    x*=0x85ebca6bu;
    return (x^(x>>13))&65535u;
}
int wmain(int argc,wchar_t** argv) try {
    if(argc!=2) throw std::runtime_error("expected SDK HLSL path");
    ComPtr<IDXGIFactory1> factory;
    Check(CreateDXGIFactory1(IID_PPV_ARGS(&factory)));
    ComPtr<IDXGIAdapter1> adapter;
    DXGI_ADAPTER_DESC1 info{};
    for(UINT i=0;;++i) {
        HRESULT hr=factory->EnumAdapters1(i,&adapter);
        if(hr==DXGI_ERROR_NOT_FOUND) throw std::runtime_error("no NVIDIA hardware adapter");
        Check(hr);
        Check(adapter->GetDesc1(&info));
        if(info.VendorId==0x10de && !(info.Flags&DXGI_ADAPTER_FLAG_SOFTWARE)) break;
        adapter.Reset();
    }
    ComPtr<ID3D11Device> device;
    ComPtr<ID3D11DeviceContext> context;
    Check(D3D11CreateDevice(adapter.Get(),D3D_DRIVER_TYPE_UNKNOWN,nullptr,0,nullptr,0,D3D11_SDK_VERSION,&device,nullptr,&context));
    ComPtr<ID3DBlob> code,errors;
    HRESULT hr=D3DCompileFromFile(argv[1],nullptr,nullptr,"MainCS","cs_5_0",D3DCOMPILE_OPTIMIZATION_LEVEL3,0,&code,&errors);
    if(FAILED(hr)&&errors) std::cerr<<static_cast<const char*>(errors->GetBufferPointer());
    Check(hr);
    ComPtr<ID3D11ComputeShader> shader;
    Check(device->CreateComputeShader(code->GetBufferPointer(),code->GetBufferSize(),nullptr,&shader));
    context->CSSetShader(shader.Get(),nullptr,0);
    std::wcout<<L"adapter="<<info.Description<<L" dedicated_bytes="<<info.DedicatedVideoMemory<<L"\n";
    std::cout<<"elements,trial,upload_command_us,gpu_dispatch_us,readback_wait_copy_us,total_us,cpu_reference_us,buffer_bytes\n";
    for(UINT h:{10u,100u,500u}) {
        const UINT w=100,n=w*h;
        D3D11_BUFFER_DESC desc{};
        desc.ByteWidth=n*4; desc.BindFlags=D3D11_BIND_UNORDERED_ACCESS;
        desc.MiscFlags=D3D11_RESOURCE_MISC_BUFFER_STRUCTURED; desc.StructureByteStride=4;
        ComPtr<ID3D11Buffer> output,readback,constants;
        Check(device->CreateBuffer(&desc,nullptr,&output));
        D3D11_UNORDERED_ACCESS_VIEW_DESC viewDesc{};
        viewDesc.ViewDimension=D3D11_UAV_DIMENSION_BUFFER; viewDesc.Buffer.NumElements=n;
        ComPtr<ID3D11UnorderedAccessView> view;
        Check(device->CreateUnorderedAccessView(output.Get(),&viewDesc,&view));
        desc.BindFlags=desc.MiscFlags=desc.StructureByteStride=0;
        desc.Usage=D3D11_USAGE_STAGING; desc.CPUAccessFlags=D3D11_CPU_ACCESS_READ;
        Check(device->CreateBuffer(&desc,nullptr,&readback));
        D3D11_BUFFER_DESC cb{}; cb.ByteWidth=16; cb.BindFlags=D3D11_BIND_CONSTANT_BUFFER;
        Check(device->CreateBuffer(&cb,nullptr,&constants));
        context->CSSetConstantBuffers(0,1,constants.GetAddressOf());
        auto makeQuery=[&](D3D11_QUERY kind) {
            D3D11_QUERY_DESC config{kind,0}; ComPtr<ID3D11Query> q;
            Check(device->CreateQuery(&config,&q)); return q;
        };
        auto disjoint=makeQuery(D3D11_QUERY_TIMESTAMP_DISJOINT);
        auto before=makeQuery(D3D11_QUERY_TIMESTAMP),after=makeQuery(D3D11_QUERY_TIMESTAMP);
        std::vector<std::uint32_t> actual(n),expected(n);
        for(UINT trial=0;trial<=8;++trial) {
            const UINT settings[]={w,h,42+trial,n};
            auto start=Clock::now();
            context->UpdateSubresource(constants.Get(),0,nullptr,settings,0,0);
            double upload=us(start);
            context->CSSetUnorderedAccessViews(0,1,view.GetAddressOf(),nullptr);
            context->Begin(disjoint.Get()); context->End(before.Get());
            context->Dispatch((w+7)/8,(h+7)/8,1);
            context->End(after.Get()); context->End(disjoint.Get());
            ID3D11UnorderedAccessView* empty=nullptr;
            context->CSSetUnorderedAccessViews(0,1,&empty,nullptr);
            auto readStart=Clock::now();
            context->CopyResource(readback.Get(),output.Get());
            D3D11_MAPPED_SUBRESOURCE m{};
            Check(context->Map(readback.Get(),0,D3D11_MAP_READ,0,&m));
            std::copy_n(static_cast<const std::uint32_t*>(m.pData),n,actual.begin());
            context->Unmap(readback.Get(),0);
            double read=us(readStart), total=us(start);
            auto freq=Read<D3D11_QUERY_DATA_TIMESTAMP_DISJOINT>(context.Get(),disjoint.Get());
            auto a=Read<UINT64>(context.Get(),before.Get()),b=Read<UINT64>(context.Get(),after.Get());
            auto c=Clock::now();
            for(UINT i=0;i<n;++i) expected[i]=Value(i,settings[2]);
            double cpu=us(c);
            if(actual!=expected) throw std::runtime_error("CPU/GPU parity failed");
            if(trial) {
                std::cout<<n<<','<<trial<<','<<upload<<',';
                if(!freq.Disjoint && freq.Frequency && b>=a) std::cout<<1e6*(b-a)/freq.Frequency;
                std::cout<<','<<read<<','<<total<<','<<cpu<<','<<(n*8+16)<<'\n';
            }
        }
    }
    return 0;
} catch(const std::exception& e) {
    std::cerr<<e.what()<<'\n';
    return 1;
}

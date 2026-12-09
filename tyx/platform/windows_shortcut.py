"""Native shortcut property-store support for Windows PowerShell."""

# WScript.Shell creates the link but cannot write its application identity.
# IPropertyStore uses the public shell property system; no pywin32 is needed.
PROPERTY_STORE_SCRIPT=r"""Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class TyXShortcutIdentity {
    [StructLayout(LayoutKind.Sequential)]
    public struct PropertyKey { public Guid Format; public uint Id; }
    [StructLayout(LayoutKind.Explicit, Size=24)]
    public struct Variant {
        [FieldOffset(0)] public ushort Type;
        [FieldOffset(8)] public IntPtr Text;
    }
    [ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
    public interface IPropertyStore {
        [PreserveSig] int GetCount(out uint count);
        [PreserveSig] int GetAt(uint index, out PropertyKey key);
        [PreserveSig] int GetValue(ref PropertyKey key, IntPtr value);
        [PreserveSig] int SetValue(ref PropertyKey key, ref Variant value);
        [PreserveSig] int Commit();
    }
    [DllImport("shell32.dll", CharSet=CharSet.Unicode, ExactSpelling=true)]
    private static extern int SHGetPropertyStoreFromParsingName(
        string path, IntPtr context, uint flags, ref Guid iid,
        [MarshalAs(UnmanagedType.Interface)] out IPropertyStore store);
    public static void Set(string path, string identity) {
        Guid iid=typeof(IPropertyStore).GUID;
        IPropertyStore store;
        Marshal.ThrowExceptionForHR(SHGetPropertyStoreFromParsingName(path,IntPtr.Zero,2,ref iid,out store));
        try {
            PropertyKey key=new PropertyKey { Format=new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), Id=5 };
            Variant value=new Variant { Type=31, Text=Marshal.StringToCoTaskMemUni(identity) };
            try {
                Marshal.ThrowExceptionForHR(store.SetValue(ref key,ref value));
                Marshal.ThrowExceptionForHR(store.Commit());
            } finally { Marshal.FreeCoTaskMem(value.Text); }
        } finally { Marshal.ReleaseComObject(store); }
    }
}
'@
"""

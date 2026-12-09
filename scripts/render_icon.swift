// Renders docs/icon.svg to docs/icon.png, the OrcaCloud listing icon, at 320x320 (the size
// OrcaCloud stores). macOS only, no dependencies:
//
//     swift scripts/render_icon.swift [docs/icon.svg] [docs/icon.png] [320]
import AppKit

let args = CommandLine.arguments
let source = args.count > 1 ? args[1] : "docs/icon.svg"
let target = args.count > 2 ? args[2] : "docs/icon.png"
let size = args.count > 3 ? Int(args[3]) ?? 320 : 320

guard let image = NSImage(contentsOf: URL(fileURLWithPath: source)) else {
    fatalError("Cannot load \(source)")
}
let rep = NSBitmapImageRep(
    bitmapDataPlanes: nil, pixelsWide: size, pixelsHigh: size, bitsPerSample: 8,
    samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB,
    bytesPerRow: 0, bitsPerPixel: 0)!
rep.size = NSSize(width: size, height: size)

NSGraphicsContext.saveGraphicsState()
NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
NSGraphicsContext.current?.imageInterpolation = .high
image.draw(in: NSRect(x: 0, y: 0, width: size, height: size))
NSGraphicsContext.restoreGraphicsState()

try rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: target))
print("Wrote \(target) (\(size)x\(size))")

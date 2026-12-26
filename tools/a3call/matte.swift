// Separate either performance with Apple's on-device Vision framework.
import Vision
import CoreImage
import Foundation

let context = CIContext()
let processor = VNGeneratePersonSegmentationRequest()
processor.qualityLevel = .accurate
processor.outputPixelFormat = kCVPixelFormatType_OneComponent8
let handler = VNSequenceRequestHandler()
let from = Int(CommandLine.arguments[1])!, to = Int(CommandLine.arguments[2])!
let caller = CommandLine.arguments.dropFirst(3).first == "caller"
let inputPath = caller ? "caller" : "walk"
let outputPath = caller ? "masks-caller" : "masks"
try FileManager.default.createDirectory(atPath: outputPath, withIntermediateDirectories: true)
for index in from...to {
  try autoreleasepool {
    let name = String(format: "%04d", index)
    let image = URL(fileURLWithPath: "\(inputPath)/\(name).jpg")
    let source = CGImageSourceCreateWithURL(image as CFURL,nil)!
    let frame = CGImageSourceCreateImageAtIndex(source,0,nil)!
    try handler.perform([processor], on: frame)
    guard let mask = processor.results?.first?.pixelBuffer else { throw CocoaError(.fileReadUnknown) }
    let mono = CIImage(cvPixelBuffer:mask, options:[.colorSpace:NSNull()])
    let output = URL(fileURLWithPath:"\(outputPath)/\(name).png")
    try context.writePNGRepresentation(of:mono, to:output, format:.L8, colorSpace:CGColorSpaceCreateDeviceGray())
    if index % 30 == 0 { print(name) }
  }
}

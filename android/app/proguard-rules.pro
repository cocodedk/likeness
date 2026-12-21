# MediaPipe reaches its Java classes from native code and reads its options through protobuf reflection,
# so R8 must keep both whole.
-keep class com.google.mediapipe.** { *; }
-keep class com.google.protobuf.** { *; }
-dontwarn com.google.mediapipe.**
-dontwarn com.google.protobuf.**

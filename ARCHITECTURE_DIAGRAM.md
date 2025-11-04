# Edge Detection Architecture - Visual Diagram

```
┌──────────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE (HTML/CSS/JS)                      │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                    STUDENT 2: SWAN HTET                         │    │
│  │                 Segmentation & Edge Detection                    │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │  Edge Detection Controls                                        │    │
│  │                                                                  │    │
│  │  ┌────────────────────────────────────────────────────────┐    │    │
│  │  │  Edge Threshold: [10]────●────────────[150]            │    │    │
│  │  │  Current Value: 50                                     │    │    │
│  │  └────────────────────────────────────────────────────────┘    │    │
│  │                                                                  │    │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │    │
│  │  │ Sobel Edge  │  │Prewitt Edge │  │ Canny Edge  │            │    │
│  │  └─────────────┘  └─────────────┘  └─────────────┘            │    │
│  │                                                                  │    │
│  │  ┌──────────────────────────────────────────────────────┐      │    │
│  │  │         🎯 Compare All Edges                         │      │    │
│  │  └──────────────────────────────────────────────────────┘      │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                           │
└──────────────────────────────────────────────────────────────────────────┘
                                    ↓
                        JavaScript Event Handler
                                    ↓
┌──────────────────────────────────────────────────────────────────────────┐
│                    applyEdgeDetection(edgeType)                          │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  const threshold = getElementById('edge-threshold').value;               │
│                                                                           │
│  if (edgeType === 'sobel')        ──────────────┐                       │
│  if (edgeType === 'prewitt')      ──────────────┼─────┐                 │
│  if (edgeType === 'canny')        ──────────────┼─────┼───┐             │
│  if (edgeType === 'edge_compare') ──────────────┼─────┼───┼───┐         │
│                                                  ↓     ↓   ↓   ↓         │
└──────────────────────────────────────────────────────────────────────────┘
                                                   ↓
                                          AJAX POST Request
                                          /apply_filter
                                          JSON payload
                                                   ↓
┌──────────────────────────────────────────────────────────────────────────┐
│                      FLASK BACKEND (Python)                              │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  @app.route('/apply_filter', methods=['POST'])                          │
│  def apply_filter():                                                     │
│      filter_name = request.json['filter']                               │
│      params = request.json['params']                                    │
│                                                                           │
│      ┌────────────────────────────────────────────────────┐            │
│      │  Filter Router                                      │            │
│      │                                                     │            │
│      │  if filter_name == 'sobel':                        │            │
│      │      → mod2_edge_sobel(img, threshold)     ────────┼────┐       │
│      │                                                     │    │       │
│      │  if filter_name == 'prewitt':                      │    │       │
│      │      → mod2_edge_prewitt(img, threshold)   ────────┼────┼─┐     │
│      │                                                     │    │ │     │
│      │  if filter_name == 'canny':                        │    │ │     │
│      │      → mod2_edge_canny(img, low, high)     ────────┼────┼─┼─┐   │
│      │                                                     │    │ │ │   │
│      │  if filter_name == 'edge_compare':                 │    │ │ │   │
│      │      → mod2_edge_compare(img, threshold)   ────────┼────┼─┼─┼─┐ │
│      └────────────────────────────────────────────────────┘    │ │ │ │ │
│                                                                 ↓ ↓ ↓ ↓ │
└──────────────────────────────────────────────────────────────────────────┘
                                                                 ↓
┌──────────────────────────────────────────────────────────────────────────┐
│                     EDGE DETECTION FUNCTIONS                             │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │  mod2_edge_sobel(input_img, threshold)                      │        │
│  │  ───────────────────────────────────────────────────         │        │
│  │  1. Convert to grayscale                                    │        │
│  │  2. Apply Sobel kernels (Gx, Gy)                            │        │
│  │  3. Calculate magnitude: sqrt(Gx² + Gy²)                    │        │
│  │  4. Normalize with np.clip()                                │        │
│  │  5. Apply threshold                                         │        │
│  │  6. Return binary edge map                                  │        │
│  └─────────────────────────────────────────────────────────────┘        │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │  mod2_edge_prewitt(input_img, threshold)                    │        │
│  │  ───────────────────────────────────────────────────         │        │
│  │  1. Convert to grayscale                                    │        │
│  │  2. Apply Prewitt kernels (float32)                         │        │
│  │  3. Calculate magnitude: sqrt(Px² + Py²)                    │        │
│  │  4. Normalize with np.clip()                                │        │
│  │  5. Apply threshold                                         │        │
│  │  6. Return binary edge map                                  │        │
│  └─────────────────────────────────────────────────────────────┘        │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │  mod2_edge_canny(input_img, low_thresh, high_thresh)        │        │
│  │  ───────────────────────────────────────────────────         │        │
│  │  1. Convert to grayscale                                    │        │
│  │  2. Call cv2.Canny() with thresholds                        │        │
│  │     a. Gaussian blur (noise reduction)                      │        │
│  │     b. Gradient calculation                                 │        │
│  │     c. Non-maximum suppression                              │        │
│  │     d. Double threshold                                     │        │
│  │     e. Edge tracking by hysteresis                          │        │
│  │  3. Return thin edge map                                    │        │
│  └─────────────────────────────────────────────────────────────┘        │
│                                                                           │
│  ┌─────────────────────────────────────────────────────────────┐        │
│  │  mod2_edge_compare(input_img, threshold)  ★ NEW! ★          │        │
│  │  ───────────────────────────────────────────────────         │        │
│  │  1. Convert to grayscale                                    │        │
│  │  2. Run Sobel edge detection                                │        │
│  │  3. Run Prewitt edge detection                              │        │
│  │  4. Run Canny edge detection                                │        │
│  │  5. Add labels to each result                               │        │
│  │  6. Add separator lines                                     │        │
│  │  7. Concatenate horizontally                                │        │
│  │  8. Return comparison image                                 │        │
│  │                                                              │        │
│  │  Output Format:                                             │        │
│  │  ┌──────────┬──────────┬──────────┐                        │        │
│  │  │  SOBEL   │ PREWITT  │  CANNY   │                        │        │
│  │  ├──────────┼──────────┼──────────┤                        │        │
│  │  │  [img]   │  [img]   │  [img]   │                        │        │
│  │  └──────────┴──────────┴──────────┘                        │        │
│  └─────────────────────────────────────────────────────────────┘        │
│                                                                           │
└──────────────────────────────────────────────────────────────────────────┘
                                    ↓
                        Encode result to base64
                                    ↓
┌──────────────────────────────────────────────────────────────────────────┐
│                          JSON RESPONSE                                    │
├──────────────────────────────────────────────────────────────────────────┤
│  {                                                                        │
│      "success": true,                                                    │
│      "original": "data:image/jpeg;base64,/9j/4AAQ...",                  │
│      "processed": "data:image/jpeg;base64,/9j/4AAQ..."                  │
│  }                                                                        │
└──────────────────────────────────────────────────────────────────────────┘
                                    ↓
                          JavaScript receives response
                                    ↓
┌──────────────────────────────────────────────────────────────────────────┐
│                         UPDATE UI                                         │
├──────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  document.getElementById('processedImage').src = data.processed;         │
│  document.getElementById('processingTime').textContent = time;           │
│  document.getElementById('filterInfo').classList.remove('hidden');       │
│                                                                           │
│  ┌──────────────────┐         ┌──────────────────┐                      │
│  │   Original       │         │    Processed     │                      │
│  │   Image          │         │    Result        │                      │
│  │                  │         │                  │                      │
│  │   [Uploaded]     │         │  [Edge Map(s)]   │                      │
│  │                  │         │                  │                      │
│  └──────────────────┘         └──────────────────┘                      │
│                                                                           │
│  ┌──────────────────────────────────────────────────────────┐           │
│  │  Filter Information                                      │           │
│  │  ─────────────────────────────────────────────────        │           │
│  │  Title: Edge Detection Comparison                       │           │
│  │  Description: Compares three edge detection operators   │           │
│  │  side-by-side: Sobel, Prewitt, and Canny...            │           │
│  │                                                          │           │
│  │  Processed in 45ms                                      │           │
│  └──────────────────────────────────────────────────────────┘           │
│                                                                           │
└──────────────────────────────────────────────────────────────────────────┘

═══════════════════════════════════════════════════════════════════════════

                           DATA FLOW SUMMARY

Upload Image
    ↓
Select Edge Detection Method
    ↓
Adjust Threshold (10-150)
    ↓
Click Button (Sobel/Prewitt/Canny/Compare)
    ↓
JavaScript reads threshold value
    ↓
AJAX POST to /apply_filter with {filter: 'name', params: {threshold: val}}
    ↓
Flask receives request
    ↓
Routes to appropriate edge detection function
    ↓
Function processes image:
    • Sobel: Gradient-based
    • Prewitt: Alternative gradient
    • Canny: Multi-stage
    • Compare: All three side-by-side
    ↓
Returns processed image
    ↓
Encode to base64
    ↓
JSON response {success, original, processed}
    ↓
JavaScript updates UI
    ↓
User sees result

═══════════════════════════════════════════════════════════════════════════

                        ALGORITHM DETAILS

┌─────────────────────────────────────────────────────────────────────┐
│  SOBEL ALGORITHM                                                    │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Input: Grayscale image I(x,y)                                     │
│                                                                      │
│  Kernels:                                                           │
│      Gx = [-1  0  1]      Gy = [-1 -1 -1]                         │
│           [-2  0  2]           [ 0  0  0]                          │
│           [-1  0  1]           [ 1  1  1]                          │
│                                                                      │
│  Process:                                                           │
│      1. Convolve I with Gx → Ix                                   │
│      2. Convolve I with Gy → Iy                                   │
│      3. Magnitude G = √(Ix² + Iy²)                                │
│      4. Normalize G to [0, 255]                                    │
│      5. Threshold: E(x,y) = { 255 if G(x,y) > T                   │
│                             {   0 otherwise                        │
│                                                                      │
│  Output: Binary edge map E(x,y)                                    │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│  PREWITT ALGORITHM                                                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Input: Grayscale image I(x,y)                                     │
│                                                                      │
│  Kernels:                                                           │
│      Px = [-1  0  1]      Py = [-1 -1 -1]                         │
│           [-1  0  1]           [ 0  0  0]                          │
│           [-1  0  1]           [ 1  1  1]                          │
│                                                                      │
│  Process: (Same as Sobel with different kernels)                   │
│      1. Convolve I with Px → Ix                                   │
│      2. Convolve I with Py → Iy                                   │
│      3. Magnitude G = √(Ix² + Iy²)                                │
│      4. Normalize G to [0, 255]                                    │
│      5. Threshold: E(x,y) = { 255 if G(x,y) > T                   │
│                             {   0 otherwise                        │
│                                                                      │
│  Output: Binary edge map E(x,y)                                    │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│  CANNY ALGORITHM                                                    │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Input: Grayscale image I(x,y), Tlow, Thigh                       │
│                                                                      │
│  Stage 1: Noise Reduction                                          │
│      G = I ⊗ Gaussian(σ=1.4)                                      │
│                                                                      │
│  Stage 2: Gradient Calculation                                     │
│      Gx = G ⊗ Sobel_x                                             │
│      Gy = G ⊗ Sobel_y                                             │
│      Magnitude: M = √(Gx² + Gy²)                                  │
│      Direction: θ = atan2(Gy, Gx)                                 │
│                                                                      │
│  Stage 3: Non-Maximum Suppression                                  │
│      For each pixel:                                               │
│          If M[x,y] < M[neighbor in gradient direction]:           │
│              Suppress M[x,y] = 0                                  │
│                                                                      │
│  Stage 4: Double Threshold                                         │
│      Strong edges: M > Thigh                                      │
│      Weak edges:   Tlow < M ≤ Thigh                              │
│      Non-edges:    M ≤ Tlow                                       │
│                                                                      │
│  Stage 5: Edge Tracking by Hysteresis                             │
│      Connect weak edges to strong edges                            │
│      Discard weak edges not connected to strong edges              │
│                                                                      │
│  Output: Thin edge map (1-pixel width)                            │
└─────────────────────────────────────────────────────────────────────┘

═══════════════════════════════════════════════════════════════════════════

                           KEY FEATURES

✅ Real-time threshold adjustment
✅ Four detection methods (Sobel, Prewitt, Canny, Compare)
✅ Side-by-side comparison visualization
✅ Professional UI with icons and styling
✅ Processing time display
✅ Educational filter descriptions
✅ Error handling and validation
✅ Fullscreen image modal
✅ Responsive design

═══════════════════════════════════════════════════════════════════════════
```

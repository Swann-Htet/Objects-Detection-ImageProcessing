#!/usr/bin/env python3
"""Test script to verify Student 3 functions are working"""

import sys
sys.path.insert(0, '/var/www/ImageProcessing')

try:
    from web_app_academic import (
        mod3_transform_translate,
        mod3_transform_scale,
        mod3_transform_rotate,
        mod3_affine_transform,
        mod3_perspective_transform,
        mod3_shear_transform,
        mod3_interpolation_compare,
        mod3_forward_mapping_demo,
        mod3_reverse_mapping_demo,
        mod3_radial_distortion_correct,
        mod3_image_registration,
        mod3_transform_flip
    )
    print("✅ All Student 3 functions imported successfully!")
    print("\nAvailable functions:")
    print("  1. mod3_transform_translate")
    print("  2. mod3_transform_scale")
    print("  3. mod3_transform_rotate")
    print("  4. mod3_affine_transform")
    print("  5. mod3_perspective_transform")
    print("  6. mod3_shear_transform")
    print("  7. mod3_interpolation_compare")
    print("  8. mod3_forward_mapping_demo")
    print("  9. mod3_reverse_mapping_demo")
    print(" 10. mod3_radial_distortion_correct")
    print(" 11. mod3_image_registration")
    print(" 12. mod3_transform_flip")
    print("\n✅ Student 3 module is ready!")
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)
except Exception as e:
    print(f"❌ Error: {e}")
    sys.exit(1)

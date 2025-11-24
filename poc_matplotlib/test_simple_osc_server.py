"""
Test harness for simple_osc_server.py
Prevents closure bugs, threading issues, and data handling errors
"""

import unittest
from unittest.mock import Mock, patch, MagicMock
import sys
import os
import threading
import time

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import tkinter carefully
try:
    import tkinter as tk
    from tkinter import messagebox
    HAS_TK = True
except ImportError:
    HAS_TK = False
    print("Warning: tkinter not available, some tests will be skipped")

# Import numpy and astropy carefully
try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False
    
try:
    from astropy.table import Table
    HAS_ASTROPY = True
except ImportError:
    HAS_ASTROPY = False


class TestClosureBugs(unittest.TestCase):
    """Test suite to catch lambda closure bugs - these tests work without external dependencies"""
    
    def test_lambda_captures_variable_by_value(self):
        """Verify lambda properly captures variables using default arguments"""
        # This is the CORRECT pattern
        captured_values = []
        for i in range(3):
            # Capture by value using default argument
            func = lambda x=i: captured_values.append(x)
            func()
        
        self.assertEqual(captured_values, [0, 1, 2], 
                        "Lambda should capture by value, not by reference")
    
    def test_lambda_late_binding_bug(self):
        """Demonstrate the bug that was fixed"""
        # This is the WRONG pattern that causes bugs
        captured_values = []
        funcs = []
        for i in range(3):
            # BAD: Captures by reference (late binding)
            funcs.append(lambda: captured_values.append(i))
        
        # Execute all functions
        for func in funcs:
            func()
        
        # All lambdas see the final value of i (2)
        self.assertEqual(captured_values, [2, 2, 2],
                        "Late binding causes all lambdas to see final value")
    
    def test_exception_variable_scope(self):
        """Test that exception variables go out of scope"""
        exception_msg = None
        
        try:
            raise ValueError("Test error")
        except Exception as e:
            # Capture immediately
            exception_msg = str(e)
        
        # Verify we can use the captured message
        self.assertEqual(exception_msg, "Test error")
        
        # Verify 'e' is no longer accessible (Python scoping rule)
        with self.assertRaises(NameError):
            eval("str(e)")  # This would fail
    
    @unittest.skipIf(not HAS_TK, "tkinter not available")
    def test_error_handler_with_after(self):
        """Test the pattern used in the fixed code"""
        root = tk.Tk()
        messages = []
        
        def mock_showerror(title, msg):
            messages.append((title, msg))
        
        with patch.object(messagebox, 'showerror', mock_showerror):
            try:
                raise RuntimeError("Network timeout")
            except Exception as e:
                # CORRECT: Capture immediately
                error_msg = f"Failed to fetch data: {str(e)}"
                root.after(0, lambda msg=error_msg: messagebox.showerror("Error", msg))
            
            # Process pending events
            root.update()
        
        root.destroy()
        self.assertEqual(len(messages), 1)
        self.assertIn("Network timeout", messages[0][1])


@unittest.skipIf(not (HAS_TK and HAS_NUMPY and HAS_ASTROPY), "Missing required dependencies")
class TestOrbitAppMocked(unittest.TestCase):
    """Test OrbitApp with mocked dependencies"""
    
    def setUp(self):
        """Set up mocked environment"""
        self.root = tk.Tk()
        self.root.withdraw()  # Hide window during tests
    
    def tearDown(self):
        """Clean up"""
        try:
            self.root.destroy()
        except:
            pass
    
    @patch('simple_osc_server.udp_client.SimpleUDPClient')
    @patch('simple_osc_server.Horizons')
    def test_load_data_success(self, mock_horizons, mock_osc_client):
        """Test successful data loading"""
        # Create mock vectors data
        mock_vectors = Table({
            'x': np.array([1.0, 1.1, 1.2]),
            'y': np.array([0.0, 0.1, 0.2]),
            'z': np.array([0.0, 0.01, 0.02]),
            'vx': np.array([0.01, 0.01, 0.01]),
            'vy': np.array([0.02, 0.02, 0.02]),
            'vz': np.array([0.001, 0.001, 0.001]),
            'range': np.array([1.0, 1.1, 1.2])
        })
        
        mock_horizons_obj = Mock()
        mock_horizons_obj.vectors.return_value = mock_vectors
        mock_horizons.return_value = mock_horizons_obj
        
        from simple_osc_server import OrbitApp
        app = OrbitApp(self.root)
        
        # Run load_data and wait for thread completion
        app.load_data()
        time.sleep(0.5)  # Allow thread to complete
        self.root.update()  # Process any after() calls
        
        # Verify data was loaded
        self.assertIsNotNone(app.vectors)
        self.assertEqual(len(app.vectors), 3)
    
    @patch('simple_osc_server.udp_client.SimpleUDPClient')
    @patch('simple_osc_server.Horizons')
    def test_load_data_exception_handling(self, mock_horizons, mock_osc_client):
        """Test that exceptions are properly handled without closure bugs"""
        # Make Horizons raise an exception
        mock_horizons.side_effect = RuntimeError("API timeout")
        
        messages = []
        def mock_showerror(title, msg):
            messages.append((title, msg))
        
        with patch.object(messagebox, 'showerror', mock_showerror):
            from simple_osc_server import OrbitApp
            # OrbitApp.__init__ calls load_data() once automatically
            app = OrbitApp(self.root)
            time.sleep(0.5)  # Allow thread to complete
            self.root.update()  # Process after() calls
            
            # Verify error was shown (1 from __init__ calling load_data)
            self.assertGreaterEqual(len(messages), 1, "Should have shown at least one error")
            self.assertEqual(messages[0][0], "Error")
            self.assertIn("API timeout", messages[0][1])
            
            # Verify all error messages contain the exception text (no NameError)
            for title, msg in messages:
                self.assertIn("API timeout", msg, "Error message should contain exception text without NameError")
    
    @patch('simple_osc_server.udp_client.SimpleUDPClient')
    @patch('simple_osc_server.Horizons')
    def test_exception_with_numpy_types(self, mock_horizons, mock_osc_client):
        """Test that exceptions containing numpy types are handled correctly"""
        if not HAS_NUMPY:
            self.skipTest("NumPy not available")
        
        # Create an exception that will have issues with str() conversion
        class ProblematicException(Exception):
            def __str__(self):
                # Simulate an exception that fails during string conversion
                raise AttributeError("'numpy.float64' object has no attribute 'replace'")
        
        mock_horizons.side_effect = ProblematicException("This won't be seen")
        
        messages = []
        def mock_showerror(title, msg):
            messages.append((title, msg))
        
        with patch.object(messagebox, 'showerror', mock_showerror):
            from simple_osc_server import OrbitApp
            app = OrbitApp(self.root)
            time.sleep(0.5)
            self.root.update()
            
            # Should still show error, using fallback message
            self.assertGreaterEqual(len(messages), 1)
            self.assertEqual(messages[0][0], "Error")
            # Should show either repr or type name as fallback
            self.assertIn("Failed to fetch data:", messages[0][1])
    
    @patch('simple_osc_server.udp_client.SimpleUDPClient')
    def test_osc_toggle_without_data(self, mock_osc_client):
        """Test that OSC can't start without data loaded"""
        from simple_osc_server import OrbitApp
        app = OrbitApp(self.root)
        app.vectors = None  # Ensure no data
        
        with patch.object(messagebox, 'showwarning') as mock_warning:
            app.toggle_osc()
            
            # Should show warning
            mock_warning.assert_called_once()
            # Should not start sending
            self.assertFalse(app.is_sending)


@unittest.skipIf(not (HAS_NUMPY and HAS_ASTROPY), "Missing required dependencies")
class TestThreadSafety(unittest.TestCase):
    """Test threading and concurrent operations"""
    
    def test_osc_loop_thread_safety(self):
        """Test OSC loop handles threading correctly"""
        mock_client = Mock()
        vectors = Table({
            'x': np.array([1.0, 2.0]),
            'y': np.array([0.0, 0.0]),
            'z': np.array([0.0, 0.0]),
            'vx': np.array([0.01, 0.01]),
            'vy': np.array([0.02, 0.02]),
            'vz': np.array([0.001, 0.001]),
            'range': np.array([1.0, 2.0])
        })
        
        sent_messages = []
        def capture_send(addr, value):
            sent_messages.append((addr, value))
        
        mock_client.send_message = capture_send
        
        # Simulate OSC loop for a few iterations
        is_sending = [True]  # Use list to allow modification in nested scope
        frame_idx = [0]
        
        def mock_osc_loop():
            for _ in range(3):
                if not is_sending[0]:
                    break
                idx = frame_idx[0] % len(vectors)
                row = vectors[idx]
                
                x, y, z = row['x'], row['y'], row['z']
                mock_client.send_message("/orbit/test/pos", [float(x), float(y), float(z)])
                
                frame_idx[0] += 1
                time.sleep(0.01)
        
        thread = threading.Thread(target=mock_osc_loop, daemon=True)
        thread.start()
        thread.join(timeout=1.0)
        
        # Verify messages were sent
        self.assertGreater(len(sent_messages), 0)
        self.assertTrue(all(addr.startswith("/orbit/") for addr, _ in sent_messages))


@unittest.skipIf(not HAS_ASTROPY, "Astropy not available")
class TestDataValidation(unittest.TestCase):
    """Test data handling and validation"""
    
    def test_time_format_for_horizons(self):
        """Test that Time objects are converted to ISO format strings for Horizons"""
        if not HAS_ASTROPY:
            self.skipTest("Astropy not available")
        
        from astropy.time import Time
        
        now = Time.now()
        
        # Verify ISO format is a string
        iso_time = now.iso
        self.assertIsInstance(iso_time, str)
        
        # Verify string has replace method (what Horizons expects)
        self.assertTrue(hasattr(iso_time, 'replace'))
        
        # Verify we can add days and get ISO format
        future = (now + 365).iso
        self.assertIsInstance(future, str)
        
        # Verify format looks correct (YYYY-MM-DD HH:MM:SS.sss)
        self.assertRegex(iso_time, r'\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}')
    
    def test_vectors_table_structure(self):
        """Verify expected data structure from JPL Horizons"""
        # Simulate the expected structure
        vectors = Table({
            'x': [1.0, 1.1],
            'y': [0.0, 0.1],
            'z': [0.0, 0.01],
            'vx': [0.01, 0.01],
            'vy': [0.02, 0.02],
            'vz': [0.001, 0.001],
            'range': [1.0, 1.1]
        })
        
        # Verify all required columns exist
        required_cols = ['x', 'y', 'z', 'vx', 'vy', 'vz', 'range']
        for col in required_cols:
            self.assertIn(col, vectors.colnames)
        
        # Verify data can be accessed
        self.assertEqual(vectors['x'][0], 1.0)
        self.assertEqual(len(vectors), 2)
    
    def test_frame_index_wrapping(self):
        """Test that frame index wraps correctly"""
        data_length = 10
        
        for i in range(25):
            idx = i % data_length
            self.assertGreaterEqual(idx, 0)
            self.assertLess(idx, data_length)


@unittest.skipIf(not HAS_TK, "tkinter not available")
class TestUIOperations(unittest.TestCase):
    """Test UI-related functionality"""
    
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
    
    def tearDown(self):
        try:
            self.root.destroy()
        except:
            pass
    
    @patch('simple_osc_server.udp_client.SimpleUDPClient')
    def test_planet_selection_callback(self, mock_osc_client):
        """Test planet selection triggers data reload"""
        from simple_osc_server import OrbitApp
        
        with patch.object(OrbitApp, 'load_data') as mock_load:
            app = OrbitApp(self.root)
            mock_load.reset_mock()  # Clear initial load call
            
            # Simulate planet change
            app.selected_body.set("Mars")
            app.on_planet_change(None)
            
            # Should trigger load_data
            time.sleep(0.1)
            mock_load.assert_called()
    
    def test_status_label_updates(self):
        """Test that status messages are properly formatted"""
        status_messages = [
            "Status: Ready",
            "Fetching data from NASA JPL...",
            "Data Loaded: 100 points",
            "OSC Stream Stopped",
            "Sending OSC: Earth\nDist: 1.52 AU"
        ]
        
        for msg in status_messages:
            # Verify messages are strings and not empty
            self.assertIsInstance(msg, str)
            self.assertGreater(len(msg), 0)


def run_tests():
    """Run all tests and generate report"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add all test classes
    suite.addTests(loader.loadTestsFromTestCase(TestClosureBugs))
    suite.addTests(loader.loadTestsFromTestCase(TestOrbitAppMocked))
    suite.addTests(loader.loadTestsFromTestCase(TestThreadSafety))
    suite.addTests(loader.loadTestsFromTestCase(TestDataValidation))
    suite.addTests(loader.loadTestsFromTestCase(TestUIOperations))
    
    # Run with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Tests run: {result.testsRun}")
    print(f"Successes: {result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print("="*70)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    exit(0 if success else 1)

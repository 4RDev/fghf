"""
Backup and recovery manager for safe data handling (File-based system)
"""
import os
import shutil
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
from utils.logger import Logger

class BackupManager:
    """Manage file backups and configuration with automatic rotation"""
    
    def __init__(self, backup_dir: str = "backups", data_dir: str = "data"):
        self.backup_dir = Path(backup_dir)
        self.data_dir = Path(data_dir)
        self.backup_dir.mkdir(exist_ok=True)
        self.logger = Logger("BackupManager")
        
        # Backup settings
        self.max_backups = 10
        self.auto_backup_interval = timedelta(hours=6)
        self.last_auto_backup = None
    
    def create_full_backup(self) -> Optional[str]:
        """Create full system backup"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"full_backup_{timestamp}"
            backup_path = self.backup_dir / backup_name
            backup_path.mkdir(exist_ok=True)
            
            # Backup data directory
            if self.data_dir.exists():
                data_backup_dir = backup_path / "data"
                shutil.copytree(self.data_dir, data_backup_dir, dirs_exist_ok=True)
                self.logger.info("Data files backed up")
            
            # Backup configuration
            config_dir = Path("config")
            if config_dir.exists():
                shutil.copytree(config_dir, backup_path / "config", dirs_exist_ok=True)
                self.logger.info("Configuration backed up")
            
            # Create backup manifest
            manifest = {
                "timestamp": timestamp,
                "backup_type": "full",
                "files": [
                    "data/",
                    "config/"
                ],
                "created_by": "BackupManager",
                "version": "2.0.0"
            }
            
            with open(backup_path / "manifest.json", 'w') as f:
                json.dump(manifest, f, indent=2)
            
            self.logger.success(f"Full backup created: {backup_name}")
            
            # Clean up old backups
            self._cleanup_old_backups()
            
            return str(backup_path)
            
        except Exception as e:
            self.logger.error(f"Failed to create full backup: {str(e)}")
            return None
    
    def create_data_backup(self) -> Optional[str]:
        """Create data-only backup"""
        try:
            if not self.data_dir.exists():
                self.logger.warning("Data directory not found")
                return None
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"data_backup_{timestamp}"
            backup_path = self.backup_dir / backup_name
            
            shutil.copytree(self.data_dir, backup_path, dirs_exist_ok=True)
            
            self.logger.success(f"Data backup created: {backup_name}")
            return str(backup_path)
            
        except Exception as e:
            self.logger.error(f"Failed to create data backup: {str(e)}")
            return None
    
    def restore_from_backup(self, backup_path: str) -> bool:
        """Restore from backup"""
        try:
            backup_path = Path(backup_path)
            
            if not backup_path.exists():
                self.logger.error(f"Backup path not found: {backup_path}")
                return False
            
            # Check if it's a full backup or data backup
            if backup_path.is_dir():
                # Check if it's a full backup (has manifest) or data backup
                manifest_path = backup_path / "manifest.json"
                if manifest_path.exists():
                    return self._restore_full_backup(backup_path)
                else:
                    return self._restore_data_backup(backup_path)
            else:
                self.logger.error("Unknown backup format")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to restore from backup: {str(e)}")
            return False
    
    def _restore_full_backup(self, backup_path: Path) -> bool:
        """Restore from full backup"""
        try:
            # Verify backup integrity
            manifest_path = backup_path / "manifest.json"
            if not manifest_path.exists():
                self.logger.error("Backup manifest not found")
                return False
            
            with open(manifest_path, 'r') as f:
                manifest = json.load(f)
            
            self.logger.info(f"Restoring backup from {manifest['timestamp']}")
            
            # Create current backup before restoring
            current_backup = self.create_full_backup()
            if current_backup:
                self.logger.info(f"Current state backed up to: {current_backup}")
            
            # Restore data directory
            data_backup = backup_path / "data"
            if data_backup.exists():
                if self.data_dir.exists():
                    shutil.rmtree(self.data_dir)
                shutil.copytree(data_backup, self.data_dir)
                self.logger.info("Data files restored")
            
            # Restore configuration
            config_backup = backup_path / "config"
            if config_backup.exists():
                if os.path.exists("config"):
                    shutil.rmtree("config")
                shutil.copytree(config_backup, "config")
                self.logger.info("Configuration restored")
            
            self.logger.success("Full backup restored successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to restore full backup: {str(e)}")
            return False
    
    def _restore_data_backup(self, backup_path: Path) -> bool:
        """Restore from data backup"""
        try:
            # Create current backup
            current_backup = self.create_data_backup()
            if current_backup:
                self.logger.info(f"Current data backed up to: {current_backup}")
            
            # Restore data directory
            if self.data_dir.exists():
                shutil.rmtree(self.data_dir)
            shutil.copytree(backup_path, self.data_dir)
            
            # Verify restored data
            if self._verify_data_integrity():
                self.logger.success("Data backup restored successfully")
                return True
            else:
                self.logger.error("Restored data failed verification")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to restore data backup: {str(e)}")
            return False
    
    def _verify_data_integrity(self) -> bool:
        """Verify data directory integrity"""
        try:
            if not self.data_dir.exists():
                self.logger.error("Data directory does not exist")
                return False
            
            # Check for required data files/directories
            required_items = ['orders.json', 'settings.json']  # Adjust based on your file structure
            missing_items = []
            
            for item in required_items:
                item_path = self.data_dir / item
                if not item_path.exists():
                    missing_items.append(item)
            
            if missing_items:
                self.logger.warning(f"Missing data files: {missing_items}")
                # Don't fail verification for missing files, just warn
            
            # Basic integrity check - ensure JSON files are valid
            for json_file in self.data_dir.glob("*.json"):
                try:
                    with open(json_file, 'r') as f:
                        json.load(f)
                except json.JSONDecodeError:
                    self.logger.error(f"Invalid JSON file: {json_file}")
                    return False
            
            self.logger.info("Data integrity check passed")
            return True
                
        except Exception as e:
            self.logger.error(f"Data verification failed: {str(e)}")
            return False
    
    def get_available_backups(self) -> List[Dict[str, Any]]:
        """Get list of available backups"""
        backups = []
        
        try:
            for item in self.backup_dir.iterdir():
                if item.is_dir() and item.name.startswith("full_backup_"):
                    # Full backup
                    manifest_path = item / "manifest.json"
                    if manifest_path.exists():
                        with open(manifest_path, 'r') as f:
                            manifest = json.load(f)
                        
                        backups.append({
                            'name': item.name,
                            'path': str(item),
                            'type': 'full',
                            'timestamp': manifest.get('timestamp', 'unknown'),
                            'size': self._get_directory_size(item)
                        })
                
                elif item.is_dir() and item.name.startswith("data_backup_"):
                    # Data backup
                    timestamp = item.name.replace("data_backup_", "")
                    
                    backups.append({
                        'name': item.name,
                        'path': str(item),
                        'type': 'data',
                        'timestamp': timestamp,
                        'size': self._get_directory_size(item)
                    })
            
            # Sort by timestamp (newest first)
            backups.sort(key=lambda x: x['timestamp'], reverse=True)
            
        except Exception as e:
            self.logger.error(f"Error getting available backups: {str(e)}")
        
        return backups
    
    def _get_directory_size(self, directory: Path) -> int:
        """Get total size of directory"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(directory):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                total_size += os.path.getsize(filepath)
        return total_size
    
    def _cleanup_old_backups(self):
        """Remove old backups beyond retention limit"""
        try:
            backups = self.get_available_backups()
            
            if len(backups) > self.max_backups:
                backups_to_remove = backups[self.max_backups:]
                
                for backup in backups_to_remove:
                    backup_path = Path(backup['path'])
                    
                    if backup_path.exists():
                        if backup_path.is_dir():
                            shutil.rmtree(backup_path)
                        else:
                            backup_path.unlink()
                        
                        self.logger.info(f"Removed old backup: {backup['name']}")
                        
        except Exception as e:
            self.logger.error(f"Error cleaning up old backups: {str(e)}")
    
    def should_auto_backup(self) -> bool:
        """Check if automatic backup should be performed"""
        if self.last_auto_backup is None:
            return True
        
        return datetime.now() - self.last_auto_backup >= self.auto_backup_interval
    
    def perform_auto_backup(self) -> bool:
        """Perform automatic backup if needed"""
        if not self.should_auto_backup():
            return False
        
        backup_path = self.create_data_backup()
        if backup_path:
            self.last_auto_backup = datetime.now()
            self.logger.info("Automatic backup completed")
            return True
        
        return False
    
    def export_settings(self, export_path: str) -> bool:
        """Export settings to file"""
        try:
            export_data = {
                'timestamp': datetime.now().isoformat(),
                'version': '2.0.0',
                'settings': {}
            }
            
            # Export configuration files
            config_dir = Path("config")
            if config_dir.exists():
                for config_file in config_dir.glob("*.json"):
                    with open(config_file, 'r') as f:
                        export_data['settings'][config_file.name] = json.load(f)
            
            with open(export_path, 'w') as f:
                json.dump(export_data, f, indent=2)
            
            self.logger.success(f"Settings exported to: {export_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to export settings: {str(e)}")
            return False
    
    def import_settings(self, import_path: str) -> bool:
        """Import settings from file"""
        try:
            with open(import_path, 'r') as f:
                import_data = json.load(f)
            
            # Verify format
            if 'settings' not in import_data:
                self.logger.error("Invalid settings file format")
                return False
            
            # Create backup of current settings
            settings_backup = self.backup_dir / f"settings_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            settings_backup.mkdir(exist_ok=True)
            
            config_dir = Path("config")
            if config_dir.exists():
                shutil.copytree(config_dir, settings_backup / "config", dirs_exist_ok=True)
            
            # Import settings
            config_dir.mkdir(exist_ok=True)
            
            for filename, settings_data in import_data['settings'].items():
                config_file = config_dir / filename
                with open(config_file, 'w') as f:
                    json.dump(settings_data, f, indent=2)
            
            self.logger.success(f"Settings imported from: {import_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to import settings: {str(e)}")
            return False
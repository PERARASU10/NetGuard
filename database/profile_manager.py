import sqlite3
from typing import Optional, List
from database.db_manager import DBManager
from database.models import UserRegistration, NetworkProfile
from utils.logger import get_logger

logger = get_logger("ProfileManager")

class ProfileManager:
    def __init__(self, db_manager: Optional[DBManager] = None):
        self.db_manager = db_manager or DBManager()

    def save_user_registration(self, user: UserRegistration) -> UserRegistration:
        """Saves or updates user registration details."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM UserRegistration;")  # Maintain single active computer registration
            cursor.execute("""
                INSERT INTO UserRegistration (FullName, Role, Department, ComputerName, RegisteredDate)
                VALUES (?, ?, ?, ?, ?);
            """, (user.full_name, user.role, user.department, user.computer_name, user.registered_date))
            user.id = cursor.lastrowid
            conn.commit()
            logger.info("Saved user registration for %s (%s)", user.full_name, user.computer_name)
            return user

    def get_user_registration(self) -> Optional[UserRegistration]:
        """Fetches the registered computer user details."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM UserRegistration ORDER BY ID DESC LIMIT 1;")
            row = cursor.fetchone()
            if row:
                return UserRegistration(
                    id=row["ID"],
                    full_name=row["FullName"],
                    role=row["Role"],
                    department=row["Department"],
                    computer_name=row["ComputerName"],
                    registered_date=row["RegisteredDate"]
                )
            return None

    def save_network_profile(self, profile: NetworkProfile) -> NetworkProfile:
        """Saves or updates a network profile for an Ethernet adapter."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO NetworkProfile (
                    AdapterGUID, AdapterName, MACAddress, IPMode, IPAddress, SubnetMask, Gateway,
                    PrimaryDNS, SecondaryDNS, ProxyEnabled, ProxyAddress, ProxyPort, ProxyBypass, UpdatedDate
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(AdapterGUID) DO UPDATE SET
                    AdapterName=excluded.AdapterName,
                    MACAddress=excluded.MACAddress,
                    IPMode=excluded.IPMode,
                    IPAddress=excluded.IPAddress,
                    SubnetMask=excluded.SubnetMask,
                    Gateway=excluded.Gateway,
                    PrimaryDNS=excluded.PrimaryDNS,
                    SecondaryDNS=excluded.SecondaryDNS,
                    ProxyEnabled=excluded.ProxyEnabled,
                    ProxyAddress=excluded.ProxyAddress,
                    ProxyPort=excluded.ProxyPort,
                    ProxyBypass=excluded.ProxyBypass,
                    UpdatedDate=excluded.UpdatedDate;
            """, (
                profile.adapter_guid, profile.adapter_name, profile.mac_address, profile.ip_mode,
                profile.ip_address, profile.subnet_mask, profile.gateway, profile.primary_dns,
                profile.secondary_dns, 1 if profile.proxy_enabled else 0, profile.proxy_address,
                profile.proxy_port, profile.proxy_bypass, profile.updated_date
            ))
            if not profile.id:
                profile.id = cursor.lastrowid
            conn.commit()
            logger.info("Saved network profile for adapter %s (%s)", profile.adapter_name, profile.adapter_guid)
            return profile

    def get_registered_profile(self, adapter_guid: Optional[str] = None) -> Optional[NetworkProfile]:
        """Fetches registered network profile (by GUID if supplied, else first registered)."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            if adapter_guid:
                cursor.execute("SELECT * FROM NetworkProfile WHERE AdapterGUID = ?;", (adapter_guid,))
            else:
                cursor.execute("SELECT * FROM NetworkProfile ORDER BY ID ASC LIMIT 1;")
            row = cursor.fetchone()
            if row:
                return NetworkProfile(
                    id=row["ID"],
                    adapter_guid=row["AdapterGUID"],
                    adapter_name=row["AdapterName"],
                    mac_address=row["MACAddress"],
                    ip_mode=row["IPMode"],
                    ip_address=row["IPAddress"],
                    subnet_mask=row["SubnetMask"],
                    gateway=row["Gateway"],
                    primary_dns=row["PrimaryDNS"],
                    secondary_dns=row["SecondaryDNS"],
                    proxy_enabled=bool(row["ProxyEnabled"]),
                    proxy_address=row["ProxyAddress"],
                    proxy_port=row["ProxyPort"],
                    proxy_bypass=row["ProxyBypass"],
                    updated_date=row["UpdatedDate"]
                )
            return None

    def get_all_profiles(self) -> List[NetworkProfile]:
        """Retrieves all registered network profiles."""
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM NetworkProfile;")
            rows = cursor.fetchall()
            return [
                NetworkProfile(
                    id=row["ID"],
                    adapter_guid=row["AdapterGUID"],
                    adapter_name=row["AdapterName"],
                    mac_address=row["MACAddress"],
                    ip_mode=row["IPMode"],
                    ip_address=row["IPAddress"],
                    subnet_mask=row["SubnetMask"],
                    gateway=row["Gateway"],
                    primary_dns=row["PrimaryDNS"],
                    secondary_dns=row["SecondaryDNS"],
                    proxy_enabled=bool(row["ProxyEnabled"]),
                    proxy_address=row["ProxyAddress"],
                    proxy_port=row["ProxyPort"],
                    proxy_bypass=row["ProxyBypass"],
                    updated_date=row["UpdatedDate"]
                )
                for row in rows
            ]

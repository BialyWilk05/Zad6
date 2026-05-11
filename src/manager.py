from src.models import Apartment, Bill, Parameters, Tenant, TenantSettlement, Transfer, ApartmentSettlement, DebtorInfo, PaymentInfo, DebtorList
from typing import List, Tuple

class Manager:
    def __init__(self, parameters: Parameters):
        self.parameters = parameters 

        self.apartments = {}
        self.tenants = {}
        self.transfers = []
        self.bills = []
       
        self.load_data()

    def load_data(self):
        self.apartments = Apartment.from_json_file(self.parameters.apartments_json_path)
        self.tenants = Tenant.from_json_file(self.parameters.tenants_json_path)
        self.transfers = Transfer.from_json_file(self.parameters.transfers_json_path)
        self.bills = Bill.from_json_file(self.parameters.bills_json_path)

    def check_tenants_apartment_keys(self) -> bool:
        for tenant in self.tenants.values():
            if tenant.apartment not in self.apartments:
                return False
        return True

    def get_apartment_costs(self, apartment_key: str, year: int = None, month: int = None) -> float | None:
        if month is not None and (month < 1 or month > 12):
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = 0.0
        for bill in self.bills:
            if bill.apartment == apartment_key and (year is None or bill.settlement_year == year) and (month is None or bill.settlement_month == month):
                total_cost += bill.amount_pln
        return total_cost

    def get_settlement(self, apartment_key: str, year: int, month: int) -> ApartmentSettlement | None:
        if month < 1 or month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_key not in self.apartments:
            return None
        total_cost = self.get_apartment_costs(apartment_key, year, month)
        if total_cost is None:
            return None
        
        return ApartmentSettlement(
            key=f"{apartment_key}-{year}-{month}",
            apartment=apartment_key,
            year=year,
            month=month,
            total_due_pln=total_cost
        )
    
    def create_tenants_settlements(self, apartment_settlement: ApartmentSettlement) -> List[TenantSettlement] | None:
        if apartment_settlement.month < 1 or apartment_settlement.month > 12:
            raise ValueError("Month must be between 1 and 12")
        if apartment_settlement.apartment not in self.apartments:
            return None
        tenants_in_apartment = [tenant for tenant in self.tenants.values() if tenant.apartment == apartment_settlement.apartment]
        if not tenants_in_apartment:
            return []
        
        return [
            TenantSettlement(
                tenant=tenant.name,
                apartment_settlement=apartment_settlement.key,
                month=apartment_settlement.month,
                year=apartment_settlement.year,
                total_due_pln=apartment_settlement.total_due_pln / len(tenants_in_apartment)
            )
        for tenant in tenants_in_apartment ]
    
    def get_debtors_report(self, year: int, month: int) -> List[DebtorInfo]:
        debtors = []
        
        for apartment_key in self.apartments:
            apartment_settlement = self.get_settlement(apartment_key, year, month)
            if apartment_settlement is None:
                continue
            
            tenant_settlements = self.create_tenants_settlements(apartment_settlement)
            if tenant_settlements is None or len(tenant_settlements) == 0:
                continue
            
            for ts in tenant_settlements:
                tenant_transfers = sum(t.amount_pln for t in self.transfers 
                                      if t.tenant == ts.tenant and t.settlement_year == year and t.settlement_month == month)
                debt = ts.total_due_pln - tenant_transfers
                
                if debt > 0:
                    debtor = DebtorInfo(
                        tenant=ts.tenant,
                        apartment=apartment_key,
                        debt_pln=debt
                    )
                    debtors.append(debtor)
        
        return debtors
    
    def get_tenant_payment_history(self, tenant_name: str) -> List[PaymentInfo]:
        payment_history = []
        
        for transfer in self.transfers:
            if transfer.tenant == tenant_name:
                payment = PaymentInfo(
                    amount_pln=transfer.amount_pln,
                    date=transfer.date,
                    settlement_year=transfer.settlement_year,
                    settlement_month=transfer.settlement_month
                )
                payment_history.append(payment)
        
        return payment_history
    
    def get_debtors(self, apartment_key: str, month: int, year: int) -> List[DebtorList]:
        debtors = []
        
        if apartment_key not in self.apartments:
            return debtors
        
        tenants_in_apartment = [tenant for tenant in self.tenants.values() if tenant.apartment == apartment_key]
        
        apartment_settlement = self.get_settlement(apartment_key, year, month)
        if apartment_settlement is None:
            return debtors
        
        tenant_settlements = self.create_tenants_settlements(apartment_settlement)
        if tenant_settlements is None or len(tenant_settlements) == 0:
            return debtors
        
        for ts in tenant_settlements:
            total_paid = sum(t.amount_pln for t in self.transfers 
                           if t.tenant == ts.tenant and t.settlement_year == year and t.settlement_month == month)
            debt = ts.total_due_pln - total_paid
            
            if debt > 0:
                debtor_info = DebtorList(
                    tenant=ts.tenant,
                    total_due=ts.total_due_pln,
                    total_paid=total_paid,
                    debt=debt
                )
                debtors.append(debtor_info)
        
        return debtors
    
    def get_tax(self, year: int, month: int, tax_rate: float) -> int:
        total_transfers = sum(t.amount_pln for t in self.transfers 
                            if t.settlement_year == year and t.settlement_month == month)
        tax_amount = round(total_transfers * tax_rate)
        return tax_amount
    
    
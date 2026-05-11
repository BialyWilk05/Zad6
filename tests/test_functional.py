import pytest

from src.manager import Manager
from src.models import Parameters, ApartmentSettlement, TenantSettlement
from src.models import Bill


def test_total_due_pln():
    manager = Manager(Parameters())
    apartment_key = "apart-polanka"
    year = 2025
    month = 1
    
    apartment_settlement = manager.get_settlement(apartment_key, year, month)
    tenant_settlements = manager.create_tenants_settlements(apartment_settlement)
    
    assert apartment_settlement is not None, "Rozliczenie mieszkania powinno istnieć"
    assert tenant_settlements is not None, "Rozliczenia lokatorów powinny być stworzone"
    assert len(tenant_settlements) > 0, "Powinien być co najmniej jeden lokator"

    total_tenant_charges = sum(ts.total_due_pln for ts in tenant_settlements)
    
    assert total_tenant_charges == apartment_settlement.total_due_pln, (
        f"Naruszenie integralności danych: suma obciążeń lokatorów ({total_tenant_charges} zł) "
        f"musi być równa kosztom mieszkania ({apartment_settlement.total_due_pln} zł)"
    )


def test_get_tenant_debtors_report():
    manager = Manager(Parameters())
    year = 2025
    month = 1
    
    debtors = manager.get_debtors_report(year, month)
    
    assert isinstance(debtors, list), "Raport powinien być listą"
    for debtor in debtors:
        assert hasattr(debtor, 'tenant'), "Debtor powinien zawierać pole tenant"
        assert hasattr(debtor, 'apartment'), "Debtor powinien zawierać pole apartment"
        assert hasattr(debtor, 'debt_pln'), "Debtor powinien zawierać pole debt_pln (kwota zadłużenia)"
        assert debtor.debt_pln > 0, "Zadłużenie musi być dodatnie"


def test_get_tenant_payment_history():
    manager = Manager(Parameters())
    tenant_name = "tenant-1"
    
    payment_history = manager.get_tenant_payment_history(tenant_name)
    
    assert isinstance(payment_history, list), "Historia powinna być listą"
    assert len(payment_history) > 0, "Historia powinna zawierać co najmniej jedną płatność"
    
    for payment in payment_history:
        assert hasattr(payment, 'amount_pln'), "Płatność powinna zawierać kwotę"
        assert hasattr(payment, 'date'), "Płatność powinna zawierać datę"
        assert hasattr(payment, 'settlement_month'), "Płatność powinna zawierać miesiąc rozliczeniowy"
        assert hasattr(payment, 'settlement_year'), "Płatność powinna zawierać rok rozliczeniowy"
        assert payment.amount_pln > 0, "Kwota płatności musi być dodatnia"


def test_get_debtors():
    manager = Manager(Parameters())
    apartment_key = "apart-polanka"
    year = 2025
    month = 1
    
    debtors = manager.get_debtors(apartment_key, month, year)
    
    assert isinstance(debtors, list), "Dłużnicy powinni być listą"
    for debtor in debtors:
        assert hasattr(debtor, 'tenant'), "Debtor powinien zawierać pole tenant"
        assert hasattr(debtor, 'total_due'), "Debtor powinien zawierać pole total_due"
        assert hasattr(debtor, 'total_paid'), "Debtor powinien zawierać pole total_paid"
        assert hasattr(debtor, 'debt'), "Debtor powinien zawierać pole debt"
        assert debtor.total_paid < debtor.total_due, "Zaległy lokator musi płacić mniej niż powinien"


def test_get_tax():
    manager = Manager(Parameters())
    year = 2025
    month = 1
    tax_rate = 0.085
    
    tax_amount = manager.get_tax(year, month, tax_rate)
    
    assert isinstance(tax_amount, (int, float)), "Podatek powinien być liczbą"
    assert tax_amount >= 0, "Podatek nie może być ujemny"
    total_transfers = sum(t.amount_pln for t in manager.transfers 
                         if t.settlement_year == year and t.settlement_month == month)
    expected_tax = round(total_transfers * tax_rate)
    assert tax_amount == expected_tax, f"Podatek powinien wynosić {expected_tax} zł"

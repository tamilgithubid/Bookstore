import { createContext, useContext, useState, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";

const TenantContext = createContext(null);

export function TenantProvider({ children }) {
  const [tenantId, setTenantId] = useState(api.getTenantId());
  const [tenantName, setTenantName] = useState(
    localStorage.getItem("tenantName") || ""
  );
  const queryClient = useQueryClient();

  const selectTenant = useCallback((id, name) => {
    api.setTenantId(id);
    setTenantId(id);
    setTenantName(name);
    localStorage.setItem("tenantName", name);
    // Clear tenant-scoped query cache so fresh data loads for new tenant
    queryClient.removeQueries({ queryKey: ["books"] });
    queryClient.removeQueries({ queryKey: ["authors"] });
    queryClient.removeQueries({ queryKey: ["categories"] });
  }, [queryClient]);

  const clearTenant = useCallback(() => {
    api.setTenantId("");
    setTenantId("");
    setTenantName("");
    localStorage.removeItem("tenantName");
    queryClient.removeQueries({ queryKey: ["books"] });
    queryClient.removeQueries({ queryKey: ["authors"] });
    queryClient.removeQueries({ queryKey: ["categories"] });
  }, [queryClient]);

  return (
    <TenantContext.Provider
      value={{ tenantId, tenantName, selectTenant, clearTenant }}
    >
      {children}
    </TenantContext.Provider>
  );
}

export const useTenant = () => useContext(TenantContext);

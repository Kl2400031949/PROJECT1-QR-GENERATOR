package com.klu;
import java.sql.Statement;
import java.sql.Connection;
import java.sql.DriverManager;


public class App{
  public static void main(String args[]) throws Exception{
     Class.forName("com.mysql.cj.jdbc.Driver");
    Connection con = DriverManager.getConnection("jdbc:mysql://localhost:3306/sec2","root","#Tulasi09");
    if(con != null)
      System.out.println("Connected successfully");
    else
      System.out.println("Not connected...");

    Statement stmt = con.createStatement();
    String vsql = "insert into student values (33170,'Lavanya','lavanya@gmail.com')";
    int n = stmt.executeUpdate(vsql);
    System.out.println("value of n:" + n);
    con.close();
  }
}